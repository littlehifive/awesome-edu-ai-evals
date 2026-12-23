"""Write a source bundle for each candidate in an extraction round: the text agents read first.

Pass-1 agents in the health catalog spent most of their calls fetching the same kinds of text and
often stopped at the abstract. A bundle collects it once, per candidate:

- the paper's full text (paperclip, else arXiv's HTML), trimmed to the lines about the data, its
  release, languages, countries, grades, raters and scoring;
- up to two Hugging Face dataset cards, with front matter (license, size) and the file listing;
- the GitHub README and the repository's license line;
- grey-literature pages (text or PDF);
- the record abstracts, when there is no full text.

Bundles go to search/work/bundles/<cid>.md. Source text is cached in search/raw/sources/ by
sources.py, and the card step reads the same cache.

Usage:
    uv run scripts/bundles.py --round N [--workers 4] [--retry-empty] [--cids r1-c0001,r1-c0002]
"""

from __future__ import annotations

import argparse
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

import sources
from common import WORK, read_jsonl

OUT = WORK / "bundles"
PAPER_CAP, CARD_CAP, README_CAP, PAGE_CAP, PAGE_CAP_WITH_PAPER, ABS_CAP = 24000, 8000, 6000, 12000, 5000, 1500

KEYWORDS = re.compile(
    r"dataset|corpus|benchmark|release|available|download|licen[cs]e|github|hugging ?face|language|countr|"
    r"region|school|grade|student|learner|pupil|teacher|tutor|annotat|rater|expert|curricul|syllab|exam|"
    r"item|question|dialogue|conversation|transcript|essay|rubric|criteri|dimension|evaluat|scor|metric|"
    r"agreement|kappa|split|test set|collect|recruit|participant|crowd|synthetic|generat|translat|"
    r"limitation|human|judge|accuracy|baseline", re.I)
BOOST = re.compile(
    r"licen[cs]e|available at|publicly available|github\.com|huggingface\.co|download|we release|released|"
    r"countr(y|ies)|curricul|national|grade \d|k-12|primary school|secondary school|kappa|krippendorff|"
    r"inter-?(rater|annotator)|agreement|request", re.I)


def section(title: str, body: str) -> str:
    # Headings inside cards and READMEs drop two levels, so the bundle's own sections stand out.
    body = re.sub(r"^(#{1,4}) ", r"##\1 ", body.strip(), flags=re.M)
    return f"\n## {title}\n\n{body}\n"


def build(c: dict, force: bool) -> tuple[str, dict]:
    recs = c["records"]
    got = {"paper": False, "card": False, "readme": False, "page": False, "abstracts": False}
    missing, parts = [], []

    # Paper: the first record whose full text can be reached.
    pids = []
    for r in recs:
        if r.get("paperclip_id"):
            pids.append((r["paperclip_id"], r.get("url") or ""))
        if r.get("arxiv_id"):
            pids.append((f"arx_{r['arxiv_id']}", f"https://arxiv.org/abs/{r['arxiv_id']}"))
    seen = set()
    for pid, url in pids:
        if pid in seen:
            continue
        seen.add(pid)
        text = sources.paper(pid, force)
        if not text and pid.startswith("arx_"):
            text = sources.arxiv_html(pid[4:], force)
        if text:
            parts.append(section(f"Paper full text, excerpts ({url or pid})",
                                 sources.trim(text, PAPER_CAP, KEYWORDS, BOOST)))
            got["paper"] = True
            break
    if pids and not got["paper"]:
        missing.append("paper full text (" + ", ".join(p for p, _ in pids[:3]) + ")")

    # Datasets: the cards of the first two, with file listings.
    hf = list(dict.fromkeys(h for r in recs for h in (r.get("hf_ids") or [])))
    for ds in hf[:2]:
        card, files = sources.hf_card(ds, force), sources.hf_files(ds, force)
        if card or files:
            body = (card[:CARD_CAP] or "(empty card)") + (f"\n\nFiles:\n{files}" if files else "")
            parts.append(section(f"Dataset card (https://huggingface.co/datasets/{ds})", body))
            got["card"] = True
        else:
            missing.append(f"dataset card {ds}")
    if len(hf) > 2:
        parts.append(section("Other datasets linked to these records (not fetched)", "\n".join(hf[2:12])))

    # Repository: the first one.
    repos = list(dict.fromkeys(sources.repo_of(g) for r in recs for g in (r.get("github_repos") or [])))
    repos = [g for g in repos if g]
    if repos:
        readme, meta = sources.gh_readme(repos[0], force), sources.gh_meta(repos[0], force)
        if readme or meta:
            parts.append(section(f"Repository (https://github.com/{repos[0]})",
                                 (f"{meta}\n\n" if meta else "") + readme[:README_CAP]))
            got["readme"] = True
        else:
            missing.append(f"repository {repos[0]}")

    # Grey-literature pages, and other non-academic links when nothing else was reached.
    pages = list(dict.fromkeys(p for r in recs for p in (r.get("pages") or [])))
    if not any(got.values()):
        pages += [r["url"] for r in recs if r.get("url") and not sources.ACADEMIC_HOSTS.match(r["url"])]
    cap = PAGE_CAP_WITH_PAPER if got["paper"] else PAGE_CAP
    for url in list(dict.fromkeys(pages))[:2]:
        text = sources.page(url, force)
        if text:
            parts.append(section(f"Web page ({url})", text[:cap]))
            got["page"] = True
        else:
            missing.append(f"page {url}")

    # Abstracts, when there is no full text.
    if not got["paper"]:
        abstracts = [f"{r['title']} ({r.get('year') or 'n.d.'})\n{r['abstract'][:ABS_CAP]}"
                     for r in recs if r.get("abstract")][:3]
        if abstracts:
            parts.append(section("Abstracts (no full text was reached)", "\n\n".join(abstracts)))
            got["abstracts"] = True

    head = [f"# {c['cid']}: {c['name']}", "",
            f"Screening labels: {', '.join(f'{k} x{v}' for k, v in c['labels'].items())}", "", "Records:"]
    for r in recs:
        links = [x for x in [r.get("doi") and f"doi {r['doi']}", r.get("arxiv_id") and f"arXiv {r['arxiv_id']}",
                             *(f"hf {h}" for h in (r.get("hf_ids") or [])[:3]),
                             *(f"gh {g}" for g in (r.get("github_repos") or [])[:2]),
                             *(f"page {p}" for p in (r.get("pages") or [])[:2])] if x]
        head.append(f"- {r['id']} ({r.get('year') or 'n.d.'}, {r['label']}): {r['title']}"
                    + (f" [{'; '.join(links)}]" if links else ""))
    if missing:
        head += ["", "Not reached (try these yourself if a field needs them): " + "; ".join(missing)]
    if not parts:
        head += ["", "No source text was reached."]
    return "\n".join(head) + "\n" + "".join(parts), got


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--round", type=int, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--retry-empty", action="store_true", help="refetch sources that came back empty before")
    parser.add_argument("--cids", help="comma-separated candidate ids (default: the whole round)")
    args = parser.parse_args()

    cands = read_jsonl(WORK / "rounds" / f"r{args.round}" / "candidates.jsonl")
    if args.cids:
        want = set(args.cids.split(","))
        cands = [c for c in cands if c["cid"] in want]
    OUT.mkdir(parents=True, exist_ok=True)
    tally = {"paper": 0, "card": 0, "readme": 0, "page": 0, "abstracts": 0, "nothing": 0}
    with ThreadPoolExecutor(args.workers) as pool:
        futures = {pool.submit(build, c, args.retry_empty): c["cid"] for c in cands}
        for n, fut in enumerate(as_completed(futures), 1):
            cid = futures[fut]
            try:
                text, got = fut.result()
            except Exception as err:
                print(f"  {cid}: {type(err).__name__}: {err}", file=sys.stderr)
                continue
            (OUT / f"{cid}.md").write_text(text)
            for k, v in got.items():
                tally[k] += v
            tally["nothing"] += not any(got.values())
            if n % 25 == 0 or n == len(futures):
                print(f"  {n}/{len(futures)}", file=sys.stderr)
    print("bundles: " + ", ".join(f"{k} {v}" for k, v in tally.items()), file=sys.stderr)


if __name__ == "__main__":
    main()
