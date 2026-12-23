"""Fill each entry's `card` block: how the test works, in plain words, from its sources.

The card answers what the facets can't (schema/README.md, `card`): what the model has to do, how
the items were made, one example item, how an output becomes a score, who or what judges it, on
what scale, whether the judging was checked against people, what the scores mean, how the scoring
was carried out, the headline result, and the authors' own limitations. One structured request per
entry writes all eleven fields. Empty strings mean the sources don't say.

Source text comes from the shared cache that the bundles step filled (scripts/sources.py): the
paper's full text (paperclip, arXiv's HTML, or the ACL Anthology PDF), the Hugging Face dataset
cards, the GitHub README, report and project pages, and the record abstracts when nothing else is
reachable. A source missing from the cache is fetched into it. The entry's terms file
(terms/<id>.yaml), if it exists, adds the scoring terms already copied from the source.

Requests go to gpt-6.1-sol on the Flex tier (batch prices, minutes instead of hours). The Batch API
is the fallback at the same price; nothing runs at the standard price. Every run is recorded in
costs.csv, and a run that would pass the budget cap stops before it starts (scripts/costs.py).
Results go to search/work/cards_results.jsonl; `apply` writes them into entries/*.yaml, which is
the committed done-set: entries whose card has every field are skipped.

Usage:
    uv run scripts/build_cards.py test --ids a,b                  # Flex; prints the fields, writes nothing
    uv run scripts/build_cards.py run [--ids a,b] [--workers 8] [--dry-run] [--force] [--allow-over]
    uv run scripts/build_cards.py submit [--ids a,b] [--force]    # Batch API fallback, same price
    uv run scripts/build_cards.py collect
    uv run scripts/build_cards.py apply [--ids a,b]               # write the cards into entries/*.yaml
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date

import openai
import yaml
from openai import OpenAI

import costs
import sources
from common import ROOT, WORK, load_env, load_yaml, read_jsonl, write_jsonl
from screen import call_flex
from validate import load_entries

RESULTS = WORK / "cards_results.jsonl"
BATCHES = WORK / "cards_batches.json"
MODEL = "gpt-6.1-sol"
PROMPT = "edu-card-v1"
STAGE = "cards"
FAILED = ("failed", "expired", "cancelled")
OUT_TOKENS = 1000  # per entry, reasoning included, for the cost projection (about 540 in the anchor test)

# The order of the card in schema/entry.schema.json and on the site.
FIELDS = ["task", "items_built", "example", "scoring", "judge", "scale", "validation", "score_meaning",
          "annotation_process", "results", "limitations"]

SYSTEM = """You write the card for one entry in a catalog of benchmarks and evaluation frameworks for generative AI in education: tutoring and feedback dialogues, essay and short-answer scoring, exam and curriculum questions, and generation of questions, lesson plans or feedback. You get the entry's current facts, the scoring terms already copied from it, and text from its sources. Fill the fields below from the provided text only.

Style: plain, specific English that a non-specialist can read. Use the numbers, names and roles the source gives (how many items, which model grades, how many teachers rated). Write full sentences with no label in front. No marketing words, no "not only ... but", no "serves as", no hedging, no em dashes. Don't repeat the catalog summary; add what it leaves out. Say each fact once, in the field it belongs to. When the text does not say, return an empty string or leave the missing part out; never mention the text you were given or what it lacks ("the paper does not report"). Never guess.

Fields:
- task: What any model under test has to do with each item, in one sentence. Describe the test, not the authors' own model, prompting or fine-tuning. Examples: "Write the next tutor turn in a math tutoring dialogue in which the student has made a mistake." "Score a student's argumentative essay on the 1 to 6 holistic scale the teachers used." "Answer four-option multiple-choice questions from Indonesian school exams." "Write a lesson plan for a given grade, subject and learning objective."
- items_built: How the test items (questions, dialogues, essays, prompts) were created: by whom, from what sources, how many, and how they were checked. For example teachers tutoring a simulated student, crowdworkers role-playing tutor and student, essays students wrote as schoolwork, or questions taken from national exams or textbooks. One or two sentences. For a framework with no items, say what it is meant to be applied to and how it was developed.
- example: One example item quoted from the source (a question, a dialogue excerpt, an essay prompt), at most 350 characters, cut with "..." if longer. Empty if the text gives none.
- scoring: How a model's output turns into a score: what is compared with what, by whom or what, and how item scores are combined into the reported number. One or two sentences.
- judge: Who or what assigns the scores, as specifically as the text says: the number and background of human raters (teachers, tutors, trained annotators, crowdworkers), the model used as a grader, a trained scorer, or "exact match with the answer key". One short sentence.
- scale: The per-item scale and the final metric, as a short phrase. Examples: "Each tutor response is labeled Yes, To some extent or No on eight dimensions; a tutor's score is the share of responses with the desired label." "Holistic scores from 1 to 6; agreement with the human scores as quadratic weighted kappa."
- validation: How the scoring was checked, such as agreement between an LLM judge and teachers, or between human raters, with the numbers reported (kappa, correlation, percent agreement). Empty if not reported.
- score_meaning: What the scale stands for and how the reported number is read: what each level, point or label means (the anchors of a rubric, the pass mark, what counts as a failure), what a higher value means, and what a score of a given size tells a reader about the model. One or two sentences.
- annotation_process: How the scoring or labeling was carried out in practice: how many raters or grader runs scored each item, how raters were recruited, trained or calibrated, the stages (for example independent rating, then discussion or adjudication by a third rater), and how disagreements were resolved. Two or three sentences. If outputs are compared with an answer key or a reference text automatically, say so in one sentence.
- results: The headline result at release: the best model and its score, and a human baseline (teachers, expert tutors, or agreement between human raters) if reported. At most two sentences. Empty if none.
- limitations: Limitations the authors state themselves, in one sentence. Empty if none stated.

When the model's job is to reproduce human scores or labels (essay scoring, short-answer grading, judging tutor responses), the human scores are the reference: scoring and judge describe how the model's predictions are compared with them, and annotation_process describes how the human scores were produced.

If the only text is an abstract or a short dataset card, leave scoring, judge, scale, validation, score_meaning, annotation_process and results empty unless that text states them. Do not fill a field from what you know about the benchmark from elsewhere."""

SCHEMA = {"type": "object", "properties": {f: {"type": "string"} for f in FIELDS},
          "required": FIELDS, "additionalProperties": False}

# Paper lines worth keeping: what the items are and how they are scored, with the lines about
# raters, agreement and scale anchors counted triple, since appendices and captions lose them first.
KEYWORDS = re.compile(
    r"evaluat|scor|metric|rubric|grader|grading|judge|rater|annotat|likert|scale|anchor|accuracy|\bf1\b|"
    r"\bqwk\b|agreement|kappa|correlat|example|collect|generat|written by|teacher|tutor|educator|expert|"
    r"student|learner|pupil|baseline|result|limitation|criteri|dataset|question|dialogue|conversation|"
    r"essay|answer|curat|review|valid|label|human|correct|benchmark|framework|dimension|categor|prompt|"
    r"respons|adjudicat|consensus|calibrat|train|disagree|threshold|independent|blind|round|interpret", re.I)
BOOST = re.compile(
    r"agreement|kappa|krippendorff|inter-?rater|inter-?annotator|validat|correlat|consensus|adjudicat|"
    r"calibrat|disagree|independent(ly)?|blind|likert|anchor|threshold|pass(ing)? (mark|score)|gold label|"
    r"quadratic weighted|\bqwk\b|macro.?f1", re.I)
PAPER_CAP, HF_CAP, GH_CAP, PAGE_CAP, PAGE_CAP_WITH_PAPER, ABS_CAP, NOTES_CAP = (
    32000, 10000, 6000, 12000, 5000, 3000, 1000)
ACL = re.compile(r"^https?://(?:www\.)?aclanthology\.org/([\w.-]+?)/?$", re.I)


# ---------- Sources ----------
def url_of(pid: str) -> str:
    """A paperclip id as a link, or "" for a corpus id."""
    if pid.startswith("arx_"):
        return f"https://arxiv.org/abs/{pid[4:]}"
    if re.match(r"^PMC\d+$", pid):
        return f"https://pmc.ncbi.nlm.nih.gov/articles/{pid}/"
    return ""


def paper_ids(links: dict, recs: list[dict]) -> list[tuple[str, str]]:
    """Candidate (paperclip id, url) pairs for the entry's paper: its own links first, then its records."""
    out, seen = [], set()

    def add(pid: str | None, url: str) -> None:
        if pid and pid not in seen:
            seen.add(pid)
            out.append((pid, url or url_of(pid)))
    if links.get("arxiv"):
        add(f"arx_{links['arxiv']}", "")
    if links.get("pmcid"):
        add(links["pmcid"], "")
    for r in recs:
        add(r.get("paperclip_id"), url_of(r.get("paperclip_id") or "") or r.get("url") or "")
        if r.get("arxiv_id"):
            add(f"arx_{r['arxiv_id']}", "")
        if r.get("pmcid"):
            add(r["pmcid"], "")
    return out


def paper_text(links: dict, recs: list[dict]) -> tuple[str, str]:
    for pid, url in paper_ids(links, recs):
        text = sources.paper(pid)
        if not text and pid.startswith("arx_"):
            text = sources.arxiv_html(pid[4:])
        if text:
            return text, url
    # Papers outside paperclip and arXiv, as many BEA workshop papers are: the ACL Anthology PDF,
    # or the paper link itself when it is a PDF.
    link = links.get("paper") or ""
    m = ACL.match(link)
    pdf = f"https://aclanthology.org/{m.group(1)}.pdf" if m else (link if link.lower().endswith(".pdf") else "")
    if pdf:
        text = sources.page(pdf)
        if len(text) > 4000:
            return text, link
    return "", ""


def is_resource(r: dict) -> bool:
    """A dataset, repository or page record rather than a paper. Only these lend the entry their
    Hugging Face ids and repositories: dedup also merges into a paper any dataset whose card cites it."""
    return not r.get("doi") and not r.get("arxiv_id")


def gather(e: dict, records: dict[str, dict]) -> dict:
    """The entry's source text, trimmed, as a bundle of parts."""
    L = e.get("links") or {}
    recs = [records[r] for r in (e.get("provenance") or {}).get("records") or [] if r in records]
    # A record found on an off-limits site (data/claude_off_limits.yaml) carries that site's text in its
    # abstract and pages, so it is left out entirely.
    recs = [r for r in recs if not sources.off_limits(r.get("url") or "")
            and not any(sources.off_limits(p) for p in r.get("pages") or [])]
    b = {"paper": "", "paper_url": "", "hf": [], "gh": "", "gh_url": "", "pages": [], "abstracts": [],
         "abstract_url": ""}

    text, url = paper_text(L, recs)
    if text:
        b["paper"], b["paper_url"] = sources.trim(text, PAPER_CAP, KEYWORDS, BOOST), url

    hf = list(L.get("huggingface") or []) or [h for r in recs if is_resource(r) for h in r.get("hf_ids") or []]
    for ds in list(dict.fromkeys(hf))[:2]:
        card = re.sub(r"^---\n.*?\n---\n", "", sources.hf_card(ds), count=1, flags=re.S).strip()
        if card:
            b["hf"].append({"id": ds, "text": card[:HF_CAP]})

    repos = [sources.repo_of(L["code"])] if "github.com" in (L.get("code") or "") else []
    repos += [sources.repo_of(g) for r in recs if is_resource(r) for g in r.get("github_repos") or []]
    repo = next((g for g in repos if g), "")
    if repo:
        readme = sources.gh_readme(repo)
        if readme:
            b["gh"], b["gh_url"] = readme[:GH_CAP], f"https://github.com/{repo}"

    # Report and project pages from the entry's links; the records' pages only when nothing else was reached.
    pages = [L.get(k) for k in ("report", "website", "dataset")]
    if not (b["paper"] or b["hf"] or b["gh"]):
        pages += [p for r in recs for p in r.get("pages") or []] + [r.get("url") for r in recs]
    pages = [p for p in dict.fromkeys(pages) if p and not sources.ACADEMIC_HOSTS.match(p)]
    cap = PAGE_CAP_WITH_PAPER if b["paper"] else PAGE_CAP
    for p in pages[:2]:
        text = sources.page(p)
        if text:
            b["pages"].append({"url": p, "text": text[:cap]})

    if not b["paper"]:
        b["abstracts"] = [f"{r.get('title') or ''}\n{r['abstract'][:ABS_CAP]}" for r in recs if r.get("abstract")][:3]
        b["abstract_url"] = next((r["url"] for r in recs if r.get("abstract") and (r.get("url") or "").startswith("http")),
                                 L.get("paper") or (f"https://doi.org/{L['doi']}" if L.get("doi") else ""))
    return b


def sources_of(b: dict) -> list[str]:
    urls = [b["paper_url"]] if b["paper"] else []
    urls += [f"https://huggingface.co/datasets/{h['id']}" for h in b["hf"]]
    urls += [b["gh_url"]] if b["gh"] else []
    urls += [p["url"] for p in b["pages"]]
    urls += [b["abstract_url"]] if not b["paper"] and b["abstracts"] else []
    return list(dict.fromkeys(u for u in urls if u.startswith("http")))


def source_kind(b: dict) -> str:
    if b["paper"]:
        return "paper"
    if b["hf"] or b["gh"] or b["pages"]:
        return "card, readme or page"
    return "abstracts" if b["abstracts"] else "catalog text only"


# ---------- Requests ----------
def term_names(eid: str) -> list[str]:
    path = ROOT / "terms" / f"{eid}.yaml"
    if not path.exists():
        return []
    return [str(t["term"]) for t in (load_yaml(path.read_text()) or {}).get("terms") or []]


def user_text(e: dict, b: dict, terms: list[str]) -> str:
    kind = "benchmark" if e["kind"] == "benchmark" else "evaluation framework"
    parts = [f"Entry: {e['name']} ({e['year']}, {kind})",
             f"Catalog summary: {e['summary']}",
             f"Scoring terms already copied from the source: {', '.join(terms[:40]) or 'none'}",
             f"Catalog notes: {((e.get('provenance') or {}).get('notes') or '')[:NOTES_CAP]}"]
    if b["paper"]:
        parts.append(f"\n=== Paper text, excerpts ({b['paper_url']}) ===\n{b['paper']}")
    for h in b["hf"]:
        parts.append(f"\n=== Dataset card (huggingface.co/datasets/{h['id']}) ===\n{h['text']}")
    if b["gh"]:
        parts.append(f"\n=== Repository README ({b['gh_url']}) ===\n{b['gh']}")
    for p in b["pages"]:
        parts.append(f"\n=== Web page ({p['url']}) ===\n{p['text']}")
    if b["abstracts"]:
        parts.append("\n=== Abstracts (the full text could not be reached) ===\n" + "\n\n".join(b["abstracts"]))
    return "\n".join(parts)


def request_body(user: str, model: str) -> dict:
    # The system prompt is the same for every entry and comes first, so the API bills it at the
    # cached-input rate; prompt_cache_key keeps the requests on the same cache.
    return {
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
        "response_format": {"type": "json_schema", "json_schema": {"name": "card", "strict": True, "schema": SCHEMA}},
        "reasoning_effort": "low",
        "max_completion_tokens": 4000,
        "prompt_cache_key": f"cards-{PROMPT}",
    }


def prepare(ids: list[str], model: str, entries: dict[str, dict], workers: int = 4) -> list[dict]:
    """One request per entry, with the sources it read. Sources not in the cache are fetched into it."""
    records = {r["id"]: r for r in read_jsonl(WORK / "records.jsonl")}

    def one(eid: str) -> dict:
        b = gather(entries[eid], records)
        return {"id": eid, "body": request_body(user_text(entries[eid], b, term_names(eid)), model),
                "sources": sources_of(b), "kind": source_kind(b)}

    out = {}
    with ThreadPoolExecutor(workers) as pool:
        futures = {pool.submit(one, eid): eid for eid in ids}
        for n, fut in enumerate(as_completed(futures), 1):
            eid = futures[fut]
            try:
                out[eid] = fut.result()
            except Exception as err:  # the entry stays without a card; the next run tries again
                print(f"  {eid}: sources failed ({type(err).__name__}: {err})", file=sys.stderr)
            if n % 50 == 0:
                print(f"  sources: {n}/{len(ids)}", file=sys.stderr)
    rows = [out[i] for i in ids if i in out]
    kinds = {}
    for r in rows:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    print(f"{len(rows)} requests; best source: " + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())),
          file=sys.stderr)
    return rows


def project(rows: list[dict], model: str, tier: str, allow_over: bool) -> float:
    sys_tokens = costs.estimate_tokens(SYSTEM)
    total = sum(sys_tokens + costs.estimate_tokens(r["body"]["messages"][1]["content"]) + 20 for r in rows)
    cached_share = (sys_tokens * len(rows) / total) if sys_tokens >= 1024 and total else 0.0
    # Assume the cache misses on the first requests of each worker; 80% of the fixed prompt cached.
    return costs.guard(STAGE, model, tier, len(rows), total, OUT_TOKENS * len(rows),
                       cached_share=cached_share * 0.8, allow_over=allow_over)


EMPTY = re.compile(r"^(n/?a|none|not (stated|reported|specified|described|given|available|applicable)"
                   r"( in the (source|text|paper))?|the (source|text|paper) does not (say|state|report|specify)"
                   r"[^.]*|unknown|empty|)\.?$", re.I)


def clean(text: str) -> str:
    """Straight quotes, no dashes, one space; a placeholder for "not stated" becomes empty."""
    text = text.replace("\u2014", ",").replace("\u2013", "-").replace("\u2019", "'").replace("\u2018", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    text = re.sub(r"\s*,\s*,", ",", text)
    text = re.sub(r"\s+", " ", text).strip()
    return "" if EMPTY.match(text) else text


def parse_card(content: str | None) -> dict | None:
    try:
        out = json.loads(content or "")
    except json.JSONDecodeError:
        return None
    return {f: clean(str(out.get(f, ""))) for f in FIELDS}


def client() -> OpenAI:
    load_env()
    return OpenAI(api_key=os.environ["OPENAI_API_KEY"])


def has_card(e: dict) -> bool:
    return all(f in (e.get("card") or {}) for f in FIELDS)


def done_ids(entries: dict[str, dict]) -> set[str]:
    """Entries with a card in entries/*.yaml (committed) or a result in the work file (gitignored)."""
    done = {r["id"] for r in read_jsonl(RESULTS) if r.get("prompt") == PROMPT and r.get("card")}
    return done | {eid for eid, e in entries.items() if has_card(e)}


def load_batches() -> list[dict]:
    return json.loads(BATCHES.read_text()) if BATCHES.exists() else []


def pending_ids(batches: list[dict]) -> set[str]:
    ids = set()
    for b in batches:
        if not b["collected"] and b.get("status") not in FAILED and b.get("prompt") == PROMPT:
            ids |= {row["custom_id"] for row in read_jsonl(WORK / b["input"])}
    return ids


def append_results(rows: list[dict]) -> None:
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    with RESULTS.open("a") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def select(args, entries: dict[str, dict], batches: list[dict]) -> list[str]:
    ids = args.ids.split(",") if args.ids else sorted(entries)
    unknown = [i for i in ids if i not in entries]
    if unknown:
        sys.exit(f"no such entries: {', '.join(unknown)}")
    skip = set() if args.force else done_ids(entries) | pending_ids(batches)
    return [i for i in ids if i not in skip]


# ---------- Commands ----------
def cmd_test(args) -> None:
    """Flex requests for a few entries; prints the fields and writes nothing but the cost ledger."""
    entries = load_entries()
    ids = args.ids.split(",")
    unknown = [i for i in ids if i not in entries]
    if unknown:
        sys.exit(f"no such entries: {', '.join(unknown)}")
    rows = prepare(ids, args.model, entries)
    project(rows, args.model, "flex", args.allow_over)
    c = client().with_options(timeout=900.0, max_retries=0)
    meter = costs.Meter(STAGE, args.model, "flex", note="test")
    try:
        for row in rows:
            resp = call_flex(c, row["body"])
            meter.add(resp.usage, resp.service_tier)
            card = parse_card(resp.choices[0].message.content) or {}
            u = resp.usage
            cached = getattr(u.prompt_tokens_details, "cached_tokens", 0) if u.prompt_tokens_details else 0
            print(f"\n## {row['id']}  (tokens in={u.prompt_tokens} cached={cached} out={u.completion_tokens} "
                  f"tier={resp.service_tier}; source: {row['kind']})")
            for f in FIELDS:
                print(f"{f}: {card.get(f, '')}")
            print("sources: " + ", ".join(row["sources"]))
    finally:
        meter.save()


def cmd_run(args) -> None:
    """Flex requests for every entry with no card yet, retried when Flex capacity is short."""
    entries = load_entries()
    ids = select(args, entries, load_batches())
    if not ids:
        print("every entry has a card", file=sys.stderr)
        return
    todo = prepare(ids, args.model, entries, args.fetch_workers)
    project(todo, args.model, "flex", args.allow_over)
    if args.dry_run or not todo:
        return
    c = client().with_options(timeout=900.0, max_retries=0)
    meter = costs.Meter(STAGE, args.model, "flex", note=args.note or "")
    today = date.today().isoformat()
    rows, failed = [], 0
    try:
        with ThreadPoolExecutor(args.workers) as pool:
            futures = {pool.submit(call_flex, c, r["body"]): r for r in todo}
            for i, fut in enumerate(as_completed(futures), 1):
                r = futures[fut]
                try:
                    resp = fut.result()
                except openai.RateLimitError:
                    print("stopping: the OpenAI account is out of quota", file=sys.stderr)
                    for f in futures:
                        f.cancel()
                    break
                except Exception as err:  # the entry stays without a card; the next run picks it up
                    failed += 1
                    print(f"  {r['id']}: request failed ({type(err).__name__})", file=sys.stderr)
                    continue
                meter.add(resp.usage, resp.service_tier)
                card = parse_card(resp.choices[0].message.content)
                if card is None:
                    failed += 1
                    print(f"  {r['id']}: unparseable output (finish: {resp.choices[0].finish_reason})", file=sys.stderr)
                    continue
                rows.append({"id": r["id"], "model": args.model, "prompt": PROMPT, "card": card,
                             "sources": r["sources"], "extracted": today})
                if len(rows) >= 25:
                    append_results(rows)
                    rows = []
                if i % 25 == 0 or i == len(futures):
                    print(f"  {i}/{len(futures)}  (${meter.cost():.2f} so far)", file=sys.stderr)
    finally:
        append_results(rows)
        meter.save()
    if failed:
        print(f"{failed} requests failed; run the same command again to retry them", file=sys.stderr)


def cmd_submit(args) -> None:
    """Batch API fallback for when Flex capacity is short for a long time. Same price as Flex."""
    entries = load_entries()
    batches = load_batches()
    ids = select(args, entries, batches)
    if not ids:
        print("nothing to submit", file=sys.stderr)
        return
    todo = prepare(ids, args.model, entries, args.fetch_workers)
    project(todo, args.model, "batch", args.allow_over)
    if args.dry_run or not todo:
        return
    c = client()
    path = WORK / f"cards_input_{int(time.time())}.jsonl"
    write_jsonl(path, [{"custom_id": r["id"], "method": "POST", "url": "/v1/chat/completions", "body": r["body"]}
                       for r in todo])
    with path.open("rb") as f:
        file = c.files.create(file=f, purpose="batch")
    batch = c.batches.create(input_file_id=file.id, endpoint="/v1/chat/completions", completion_window="24h")
    batches.append({"batch_id": batch.id, "model": args.model, "prompt": PROMPT, "n": len(todo), "input": path.name,
                    "extracted": date.today().isoformat(), "sources": {r["id"]: r["sources"] for r in todo},
                    "collected": False})
    BATCHES.write_text(json.dumps(batches, indent=2))
    print(f"submitted {batch.id}: {len(todo)} requests", file=sys.stderr)


def cmd_collect(args) -> None:
    c = client()
    batches = load_batches()
    pending = 0
    for b in batches:
        if b["collected"] or b.get("status") in FAILED:
            continue
        try:
            batch = c.batches.retrieve(b["batch_id"])
            counts = batch.request_counts
            print(f"{b['batch_id']}: {batch.status} ({counts.completed}/{counts.total} done, {counts.failed} failed)",
                  file=sys.stderr)
            if batch.status not in ("completed", *FAILED):
                pending += 1
                continue
            text = c.files.content(batch.output_file_id).text if batch.output_file_id else ""
        except openai.APIError as err:
            print(f"{b['batch_id']}: {type(err).__name__}, will retry", file=sys.stderr)
            pending += 1
            continue
        if batch.status != "completed":
            # Entries that didn't finish have no card yet; the next run picks them up.
            b["status"] = batch.status
            if not text:
                continue
        rows = []
        meter = costs.Meter(STAGE, b["model"], "batch", note=b["batch_id"])
        for line in text.splitlines():
            item = json.loads(line)
            resp = item["response"]
            if resp["status_code"] != 200:
                continue
            body = resp["body"]
            meter.add(body["usage"])
            card = parse_card(body["choices"][0]["message"]["content"])
            if card:
                rows.append({"id": item["custom_id"], "model": b["model"], "prompt": b["prompt"], "card": card,
                             "sources": b["sources"].get(item["custom_id"], []), "extracted": b["extracted"]})
        append_results(rows)
        meter.save()
        b["collected"] = True
        print(f"  collected {len(rows)} cards", file=sys.stderr)
    BATCHES.write_text(json.dumps(batches, indent=2))
    if pending:
        print(f"{pending} batch(es) still running", file=sys.stderr)
        sys.exit(2)


def cmd_apply(args) -> None:
    """Write the latest result for each entry into entries/<id>.yaml. An entry that already has a full
    card keeps it unless it is named in --ids, so hand corrections survive a re-run."""
    latest = {}
    for row in read_jsonl(RESULTS):
        if row.get("prompt") == PROMPT and row.get("card"):
            latest[row["id"]] = row
    named = set(args.ids.split(",")) if args.ids else set()
    written = kept = 0
    for eid, row in sorted(latest.items()):
        if named and eid not in named:
            continue
        path = ROOT / "entries" / f"{eid}.yaml"
        if not path.exists():  # dropped or merged since the run
            continue
        text = path.read_text()
        if not named and has_card(load_yaml(text) or {}):
            kept += 1
            continue
        block = {"card": {**{f: row["card"].get(f, "") for f in FIELDS}, "sources": row.get("sources") or [],
                          "extracted": row.get("extracted") or date.today().isoformat()}}
        dump = yaml.safe_dump(block, sort_keys=False, allow_unicode=True, width=110)
        m = re.search(r"^card:\n(?:  .*\n)*", text, flags=re.M)
        if m:
            text = text[:m.start()] + dump + text[m.end():]
        else:
            # The card goes after the facets, before signals and provenance (schema/README.md).
            at = re.search(r"^(signals|provenance):", text, flags=re.M)
            text = text[:at.start()] + dump + text[at.start():] if at else text.rstrip("\n") + "\n" + dump
        path.write_text(text)
        written += 1
    print(f"wrote cards into {written} entries" + (f"; {kept} already had one (name them in --ids to replace)"
                                                   if kept else ""), file=sys.stderr)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("test", help="Flex requests for a few entries; prints the fields, writes nothing")
    t.add_argument("--ids", required=True)
    t.add_argument("--model", default=MODEL)
    t.add_argument("--allow-over", action="store_true", help="run even if it passes the budget cap")
    for name, helptext in (("run", "Flex requests for every entry with no card yet"),
                           ("submit", "Batch API fallback, same price as Flex")):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("--ids", help="comma-separated entry ids (default: every entry with no card)")
        p.add_argument("--model", default=MODEL)
        p.add_argument("--force", action="store_true", help="redo entries that already have a card or result")
        p.add_argument("--fetch-workers", type=int, default=4, help="parallel source fetches for uncached sources")
        p.add_argument("--dry-run", action="store_true", help="print the projected cost and stop")
        p.add_argument("--allow-over", action="store_true", help="run even if it passes the budget cap")
        if name == "run":
            p.add_argument("--workers", type=int, default=8)
            p.add_argument("--note", help="a note for the cost ledger")
    sub.add_parser("collect", help="download finished batches")
    a = sub.add_parser("apply", help="write the cards into entries/*.yaml")
    a.add_argument("--ids", help="only these entries, replacing a card they already have")
    args = ap.parse_args()
    {"test": cmd_test, "run": cmd_run, "submit": cmd_submit, "collect": cmd_collect, "apply": cmd_apply}[args.cmd](args)


if __name__ == "__main__":
    main()
