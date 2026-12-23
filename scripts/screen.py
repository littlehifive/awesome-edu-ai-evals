"""Title/abstract screening through the OpenAI API, on the Flex tier.

Three stages. `title_abstract` labels every record with a small model and keeps anything uncertain.
`strict` re-screens the records it kept (benchmark, eval_framework, borderline) with a larger model
and a stricter prompt, so the full-text step only reads plausible entries. `fulltext` gives excluded
records whose open full text can be fetched (FULLTEXT_POOL) a second look with release-focused
excerpts, since many papers release their items or print their rubric without saying so in the
abstract. A record's decision is its label from the latest stage that screened it (STAGE_RANK).

Flex costs the same as the Batch API and returns in minutes, so it is the default. Nothing runs at
the standard price. Every run is recorded in costs.csv, and a run that would pass the budget cap
stops before it starts (scripts/costs.py).

Each record gets one label with a reason. Results are appended to search/work/screen_results.jsonl
and summarized in search/screening.csv (committed; it stands in for the work file on a fresh
checkout, so nothing is screened twice).

Calibration: search/calibration.csv holds hand labels for a sample of records. `agree` compares a
stage and model with those labels (and optionally with another model), so the model and prompt are
chosen on evidence before the full run.

Usage:
    uv run scripts/screen.py test --ids r_abc,r_def [--stage S] [--model M]
    uv run scripts/screen.py flex [--stage S] [--model M] [--gold] [--title-regex R] [--queries Q,...]
                                  [--ids-file F] [--limit N] [--workers 16] [--allow-over]
    uv run scripts/screen.py agree [--stage S] [--model M] [--vs-model M2]
    uv run scripts/screen.py submit [--stage S] [--model M] ...      # Batch API fallback
    uv run scripts/screen.py collect
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

try:
    import openai
    from openai import OpenAI
except ImportError:  # the site build reads decisions only and has no openai package
    openai = OpenAI = None

import costs
import sources
from common import SEARCH, WORK, load_env, read_jsonl, write_jsonl

RESULTS = WORK / "screen_results.jsonl"
BATCHES = WORK / "screen_batches.json"
GOLD = SEARCH / "calibration.csv"
FAILED = ("failed", "expired", "cancelled")

LABELS = ["benchmark", "eval_framework", "related_guidance", "survey", "borderline", "exclude"]
EXCLUDE_REASONS = ["none", "out_of_scope_task", "not_education", "not_generative_ai", "study_no_release",
                   "user_or_impact_study", "training_data", "model_or_method", "other"]

SCOPE = """Scope: a generative model (a large language model, chatbot, or speech or vision-language model) plays an educational role in natural language, in text or voice. It tutors or explains, gives feedback on or grades student work, generates or adapts learning materials and assessment items, answers learners' or teachers' questions, or helps teachers plan and teach. Users are learners from early childhood to adult, teachers, parents, or school leaders. In scope: pedagogical and tutoring dialogue benchmarks; tutoring and feedback quality; automated essay scoring and short-answer grading datasets used to evaluate language models; question, lesson, and learning-material generation; feedback to teachers on their teaching; diagnosing students' misconceptions or errors, even when framed as classification, when language models are evaluated on it; safety and bias in student-facing use; question sets taken from real school, national school-leaving, curriculum or textbook, or teacher-certification sources; and frameworks or rubrics for judging any of these. Items may include images or audio when the task is educational (a diagram question, a photographed worksheet to grade, voice tutoring, speech recognition of children reading aloud for reading assessment).

Out of scope: educational data mining with no generative model (knowledge tracing, dropout prediction, learning analytics); detecting AI-written text or plagiarism; proctoring; general reasoning or knowledge benchmarks not built for education (GSM8K, MATH, MMLU, AGIEval, BIG-bench); university-entrance and professional exams outside education (LSAT, bar, GRE, and medical, nursing, or legal licensing exams); medical and health education; vision tasks with no educational output (handwriting OCR, diagram parsing); and video-lecture understanding."""

SYSTEM = """You screen search records for awesome-edu-ai-evals, a catalog of benchmarks and evaluation frameworks for generative AI in education.

{scope}

Labels:
- benchmark: the record introduces or releases test items plus a way to score them, meant for reuse, for an in-scope task. Counts even when the paper also proposes a model. A dataset of student work (essays, short answers, math solutions) with human scores or feedback, released for reuse, counts. A Hugging Face dataset, GitHub repository, or an organization's published evaluation set whose purpose includes evaluating models on an in-scope task counts.
- eval_framework: the record defines a framework, rubric, taxonomy, or set of criteria for judging an AI model's educational outputs or behavior (for example the pedagogical quality of a tutor's replies, or the quality of AI feedback on student writing), with or without a dataset.
- related_guidance: governance guidance, policy, ethics principles, or procurement and reporting checklists for AI in education that do not define how to judge model outputs.
- survey: a survey, review, scoping review, or systematic review of benchmarks, datasets, or evaluation methods for language models in education. A review mainly about how AI is used in education or what it does to learning is exclude, user_or_impact_study.
- borderline: it could be a benchmark or eval_framework, but the title and abstract are not enough to tell. Typical cases: an evaluation study that may release its items or rubric; a dataset whose use for evaluation is unclear; a scope edge case.
- exclude: anything else. Set exclude_reason to one of:
  - out_of_scope_task: about education but outside the scope above (knowledge tracing, plagiarism or AI-text detection, a general reasoning benchmark, a professional licensing exam, medical education).
  - not_education: not about education.
  - not_generative_ai: classic machine learning or non-language AI.
  - study_no_release: a one-off evaluation of models that releases no reusable test set or rubric.
  - user_or_impact_study: a study of how students or teachers use or perceive an AI tool, or of its effect on learning, engagement, or grades (surveys, interviews, classroom pilots, A/B tests, randomized or quasi-experimental trials), rather than an evaluation of the model's outputs.
  - training_data: training or instruction-tuning data not meant for evaluation. A dataset in a language other than English, or from a low- or middle-income country, that is presented mainly for training but has a test split or is used to evaluate models is borderline, not training_data.
  - model_or_method: a new model, prompt, or method evaluated only on existing benchmarks, including essay scorers trained and tested on existing datasets.
  - other.

Examples:
- A tutoring dialogue dataset in which teachers tutor simulated students through math problems, released to evaluate tutoring models: benchmark.
- "We asked ChatGPT to grade 50 essays and compared its scores with teachers'", with no released set: exclude, study_no_release.
- "Undergraduates' perceptions of ChatGPT as a study aid": exclude, user_or_impact_study.
- "A randomized trial of an AI math tutor in Ghanaian primary schools": exclude, user_or_impact_study.
- "A Vietnamese national high-school exam dataset for evaluating LLMs": benchmark.
- "Knowledge tracing with transformers on ASSISTments": exclude, out_of_scope_task.
- "A BERT model for automated essay scoring on ASAP": exclude, model_or_method.
- "A rubric for rating the pedagogical quality of AI tutor responses": eval_framework.
- "UNESCO guidance on generative AI in education and research": related_guidance.
- "A benchmark of LLMs on US medical licensing exam questions": exclude, out_of_scope_task.
- "A Kaggle competition on predicting the misconception behind students' wrong answers to diagnostic math questions": benchmark.
- "Fine-tuning and preference data for a Yoruba and Hausa language tutor, with a held-out evaluation": borderline.

When unsure whether to include or exclude, choose borderline: missing a real benchmark costs more than an extra look. A public question-answering, dialogue, or student-work dataset in a language other than English, or from a low- or middle-income country, is borderline rather than exclude when its use for evaluation is unclear. For any label other than exclude, set exclude_reason to "none". Give the benchmark or framework name if the record states one, otherwise an empty string. Keep the reason to one sentence."""

SYSTEM_STRICT = """You make the second, stricter screening pass for awesome-edu-ai-evals, a catalog of reusable benchmarks and evaluation frameworks for generative AI in education. A first screener, told to keep anything uncertain, flagged this record as a possible benchmark, evaluation framework, or borderline case. Decide from the title and abstract (or dataset card, repository description, or web-page summary) whether it belongs in the catalog.

{scope}

Labels:
- benchmark: the record introduces a new set of test items (questions, problems, tutoring or classroom dialogues, prompts, student essays or answers with human scores, or transcripts) with a way to score model outputs, for an in-scope task, and presents it as a reusable resource: it is named as a benchmark or dataset, or the record says it is released, public, or available on request, or the record is itself a Hugging Face dataset, GitHub repository, or published evaluation set. A paper that also proposes a model counts if it introduces such a test set. A public question-answering, dialogue, or student-work dataset for an in-scope task also counts when it has a test split or the record evaluates models on it, even if it is presented mainly for building systems; this matters most for datasets in languages other than English. If such a dataset is in a language other than English, or from a low- or middle-income country, choose borderline rather than training_data even when it is introduced as a training resource, unless the record says it has no evaluation use. A released dataset of student work (essays, short answers, solutions, spoken or read-aloud responses) with human scores counts even when the record tests no generative model. Exam and curriculum question sets count only when the items come from real K-12, national school-leaving, curriculum or textbook, or teacher-certification sources. Essay-scoring and short-answer grading datasets released before 2019 count only when the record uses them to evaluate a generative language model.
- eval_framework: the record proposes a framework, rubric, taxonomy, scale, checklist, questionnaire, codebook, or evaluation protocol (for example blind comparisons of models by educators against stated teaching criteria) for judging AI models' educational outputs or behavior, and presents it for others to apply or describes it in enough detail to reuse. Substantially extending an existing framework counts. A study that only applies an existing instrument unchanged (a readability formula, a generic Likert accuracy scale) does not count.
- borderline: only the full text or the repository can settle it. Use it when the record builds a new test set, annotated set of model outputs, or rubric for an in-scope task that is more than a handful of ad hoc questions (for example dozens of items with expert annotations, several languages, countries, or subjects, a named set, or a validated rubric) but does not say whether it is released; papers often release data without saying so in the abstract. Also use it for a dataset or repository record whose short description points to an evaluation set, harness, or rubric for an in-scope task but is too thin to judge. Do not use borderline when the record plainly gives no reusable resource.
- survey: a survey, review, scoping review, or systematic review of benchmarks, datasets, or evaluation methods for language models in education. A review mainly about how AI is used in education or what it does to learning is exclude, user_or_impact_study.
- related_guidance: governance guidance, policy, ethics principles, or procurement and reporting checklists for AI in education that do not define how to judge model outputs.
- exclude, with exclude_reason:
  - study_no_release: a one-off evaluation of chatbots (often ChatGPT, Gemini, or similar) on a small set of questions, essays, or tasks assembled for the study, or on existing materials, such as "we asked ChatGPT to explain 40 physics problems and teachers rated the answers", with no sign the set is named, released, or meant for reuse and nothing that makes a release likely. This is the most common exclusion.
  - user_or_impact_study: how students or teachers use or perceive an AI tool, or its effect on learning, engagement, or grades (surveys, interviews, classroom pilots, A/B tests, randomized or quasi-experimental trials).
  - model_or_method: a new model, prompt, or method evaluated only on existing benchmarks.
  - training_data: training or instruction-tuning data not meant for evaluation.
  - out_of_scope_task, not_education, not_generative_ai, or other.

A blog post, report, or program page counts as a benchmark or eval_framework when it describes its items or rubric in enough detail for others to reuse or learn from (named criteria, item counts, how outputs are scored). A page that only says an organization evaluated its tool is exclude, study_no_release.

The catalog lists resources that others can reuse. Missing a real one costs more than sending a doubtful record on to a reader who checks the full text, so when a record could hold such a resource and only the full text can tell, choose borderline. For any label other than exclude, set exclude_reason to "none". Give the benchmark or framework name if the record states one, otherwise an empty string. Keep the reason to one sentence."""

FULLTEXT_INTRO = """You make a full-text check for awesome-edu-ai-evals, a catalog of reusable benchmarks and evaluation frameworks for generative AI in education. Earlier screeners excluded this record from its title and abstract alone. You now also see excerpts from its full text, chosen for statements about data release, where the test items come from, how outputs are scored, and rubrics. Decide again, from the title, abstract, and excerpts, whether it belongs in the catalog.

Reading the excerpts: a statement that the test items, scored student work, annotated model outputs, or rubric are released (a GitHub, Hugging Face, Zenodo, OSF, or similar link to them, a data-availability statement, or "available on request") makes a study a benchmark or eval_framework under the rules below, even when the abstract says nothing about it. A link to code alone (a model, a training or grading pipeline) does not. A rubric, scale, codebook, or set of criteria for judging AI models' educational outputs that the paper sets out in full (criteria with definitions or score levels) is an eval_framework. Where the items come from decides exam and curriculum question sets: items collected from real school textbooks, workbooks, curricula, or school or national exams are in scope even when the paper calls itself a reasoning benchmark. If the excerpts show no release and no reusable rubric, a one-off study stays study_no_release."""

SYSTEM_FULLTEXT = (FULLTEXT_INTRO + SYSTEM_STRICT[SYSTEM_STRICT.index("\n\n{scope}"):]).replace(
    "The catalog lists resources that others can reuse. Missing a real one costs more than sending a doubtful record on to a reader who checks the full text, so when a record could hold such a resource and only the full text can tell, choose borderline.",
    "The catalog lists resources that others can reuse. The excerpts are a selection, not the whole paper: use borderline only when they point to a release or a reusable rubric but don't settle it.")
assert SYSTEM_FULLTEXT.count("use borderline only when they point") == 1

# Excluded records that get the full-text check, by the stage and reason that excluded them. Chosen from
# the exclusion spot-check (calibration set C, docs/screening-decisions.md).
FULLTEXT_POOL = {("strict", "study_no_release"), ("strict", "out_of_scope_task"), ("strict", "training_data"),
                 ("strict", "model_or_method"), ("title_abstract", "study_no_release"),
                 ("title_abstract", "model_or_method")}
FULLTEXT_CAP = 6000
FULLTEXT_KEYWORDS = re.compile(
    r"dataset|benchmark|corpus|release|available|github|hugging ?face|zenodo|osf\.io|figshare|download|"
    r"licen[cs]e|rubric|criteri|scale|codebook|annotat|rater|expert|textbook|workbook|curricul|exam|grade|"
    r"school|collect|item|question|test set|split|request", re.I)
FULLTEXT_BOOST = re.compile(
    r"github\.com|huggingface\.co|zenodo|osf\.io|figshare|publicly available|available at|"
    r"available (up)?on (reasonable )?request|data availability|we release|will be released|are released|"
    r"open-source|rubric|codebook|textbook|curricul|national exam", re.I)
EXCERPTS: dict[str, str] = {}
STAGE_RANK = {"title_abstract": 0, "strict": 1, "fulltext": 2}

SCHEMA = {
    "type": "object",
    "properties": {
        "label": {"type": "string", "enum": LABELS},
        "exclude_reason": {"type": "string", "enum": EXCLUDE_REASONS},
        "name": {"type": "string"},
        "reason": {"type": "string"},
    },
    "required": ["label", "exclude_reason", "name", "reason"],
    "additionalProperties": False,
}

KEEP = {"benchmark", "eval_framework", "borderline"}
STAGES = {
    "title_abstract": {"model": "gpt-6-luna", "prompt": "edu-v2",
                       "system": SYSTEM.replace("{scope}", SCOPE), "out_tokens": 150},
    "strict": {"model": "gpt-6.1-sol", "prompt": "edu-strict-v2",
               "system": SYSTEM_STRICT.replace("{scope}", SCOPE), "out_tokens": 150},
    "fulltext": {"model": "gpt-6.1-sol", "prompt": "edu-fulltext-v1",
                 "system": SYSTEM_FULLTEXT.replace("{scope}", SCOPE), "out_tokens": 150},
}


def record_text(r: dict, stage: str = "title_abstract") -> str:
    tracks = r.get("tracks") or []
    if r["hf_ids"] and not r["doi"] and not r["arxiv_id"]:
        kind = "Hugging Face dataset card excerpt"
    elif r["github_repos"] and not r["doi"] and not r["arxiv_id"]:
        kind = "GitHub repository description"
    elif tracks == ["grey"]:
        kind = "Web page or report summary"
    else:
        kind = "Abstract"
    lines = [
        f"Title: {r['title'] or '(none)'}",
        f"Year: {r['year'] or 'unknown'}  Venue: {r['venue'] or 'unknown'}  Type: {r['type'] or 'unknown'}",
    ]
    if r["hf_ids"]:
        lines.append("Hugging Face: " + ", ".join(r["hf_ids"][:3]))
    if r["github_repos"]:
        lines.append("GitHub: " + ", ".join(r["github_repos"][:3]))
    if tracks == ["grey"] and r.get("url"):
        lines.append(f"URL: {r['url']}")
    lines.append(f"{kind}: {(r['abstract'] or '(not available)')[:3000]}")
    if stage == "fulltext":
        lines.append("Full-text excerpts:\n" + EXCERPTS.get(r["id"], "(not available)"))
    return "\n".join(lines)


def excerpts(r: dict) -> str:
    """Release-focused excerpts of a record's open full text (paperclip, else arXiv HTML), or "".
    The text goes through the shared source cache, so the bundles step reuses it."""
    pids = ([r["paperclip_id"]] if r.get("paperclip_id") else []) + \
           ([f"arx_{r['arxiv_id']}"] if r.get("arxiv_id") else [])
    for pid in pids:
        text = sources.paper(pid)
        if not text and pid.startswith("arx_"):
            text = sources.arxiv_html(pid[4:])
        if text:
            return sources.trim(text, FULLTEXT_CAP, FULLTEXT_KEYWORDS, FULLTEXT_BOOST, head=0)
    return ""


def with_excerpts(todo: list[dict], workers: int = 6) -> list[dict]:
    """Fetch excerpts for the records (in parallel) and keep those that have them."""
    need = [r for r in todo if r["id"] not in EXCERPTS]
    with ThreadPoolExecutor(workers) as pool:
        futures = {pool.submit(excerpts, r): r["id"] for r in need}
        for i, fut in enumerate(as_completed(futures), 1):
            try:
                EXCERPTS[futures[fut]] = fut.result()
            except Exception:  # an unreachable paper just stays excluded
                EXCERPTS[futures[fut]] = ""
            if i % 200 == 0:
                print(f"  full text: {i}/{len(need)}", file=sys.stderr)
    kept = [r for r in todo if EXCERPTS.get(r["id"])]
    print(f"full text found for {len(kept)} of {len(todo)} records", file=sys.stderr)
    return kept


def request_body(r: dict, stage: str, model: str) -> dict:
    # The system prompt is identical for every record and comes first, so the API bills it at the
    # cached-input rate; prompt_cache_key keeps the requests on the same cache.
    return {
        "model": model,
        "messages": [{"role": "system", "content": STAGES[stage]["system"]},
                     {"role": "user", "content": record_text(r, stage)}],
        "response_format": {"type": "json_schema",
                            "json_schema": {"name": "screen", "strict": True, "schema": SCHEMA}},
        "reasoning_effort": "low",
        "max_completion_tokens": 2000,
        "prompt_cache_key": f"screen-{STAGES[stage]['prompt']}",
    }


def client() -> OpenAI:
    load_env()
    return OpenAI(api_key=os.environ["OPENAI_API_KEY"])


def decisions() -> list[dict]:
    """Every screening result: the work file (gitignored), plus the rows of search/screening.csv
    (committed) for records the work file doesn't have, so a fresh checkout doesn't re-screen them."""
    rows = read_jsonl(RESULTS)
    seen = {r["id"] for r in rows}
    path = SEARCH / "screening.csv"
    if path.exists():
        with path.open(newline="") as f:
            for r in csv.DictReader(f):
                if r["id"] not in seen:
                    r.setdefault("prompt", STAGES.get(r["stage"], {}).get("prompt", ""))
                    rows.append(r)
    return rows


def screened_ids(stage: str, model: str) -> set[str]:
    """Records already screened at this stage with this model and prompt. A later stage's result
    also counts for title_abstract, since a record only reaches a later stage through it."""
    done = set()
    for r in decisions():
        if r["stage"] == stage and r["model"] == model and r["prompt"] == STAGES[stage]["prompt"]:
            done.add(r["id"])
        elif stage == "title_abstract" and r["stage"] != "title_abstract":
            done.add(r["id"])
    return done


def latest_decisions(model: dict[str, str] | None = None) -> dict[str, dict]:
    """Each record's decision: its last result from the latest stage that screened it (STAGE_RANK).
    model: {stage: model} to count only that model's results at a stage; by default the models in
    STAGES, so calibration runs of other models on the same records never decide anything."""
    model = chosen_models() if model is None else model
    latest = {}
    for row in decisions():
        if model and row["stage"] in model and row["model"] != model[row["stage"]]:
            continue
        prev = latest.get(row["id"])
        if prev is None or STAGE_RANK.get(row["stage"], 0) >= STAGE_RANK.get(prev["stage"], 0):
            latest[row["id"]] = row
    return latest


def chosen_models() -> dict[str, str]:
    return {stage: cfg["model"] for stage, cfg in STAGES.items()}


def pending_ids(batches: list[dict]) -> set[str]:
    """Records in submitted batches that are neither collected nor failed."""
    ids = set()
    for b in batches:
        if not b["collected"] and b.get("status") not in FAILED:
            ids |= {row["custom_id"] for row in read_jsonl(WORK / b["input"])}
    return ids


def append_results(rows: list[dict]) -> None:
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    with RESULTS.open("a") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def parse_choice(content: str | None) -> dict:
    try:
        return json.loads(content or "")
    except json.JSONDecodeError:
        return {"label": "borderline", "exclude_reason": "none", "name": "",
                "reason": "unparseable model output"}


def gold_rows() -> list[dict]:
    if not GOLD.exists():
        return []
    with GOLD.open(newline="") as f:
        return list(csv.DictReader(f))


def select(args, stage: str, model: str) -> list[dict]:
    """The records a run should screen: eligible for the stage, not yet screened with this model
    and prompt, not in a running batch, and matching the filters."""
    records = read_jsonl(args.input)
    if stage == "strict":
        # First-pass decisions only: a strict result from another model must not hide a record.
        first = latest_decisions({"title_abstract": chosen_models()["title_abstract"], "strict": "",
                                  "fulltext": ""})
        rescue = set(getattr(args, "rescue", []) or [])
        records = [r for r in records if r["id"] in first and (
            first[r["id"]]["label"] in KEEP
            or (first[r["id"]]["label"] == "exclude" and first[r["id"]]["exclude_reason"] in rescue))]
    if stage == "fulltext":
        dec = latest_decisions()
        records = [r for r in records if r["id"] in dec and dec[r["id"]]["label"] == "exclude"
                   and (dec[r["id"]]["stage"], dec[r["id"]]["exclude_reason"]) in FULLTEXT_POOL
                   and (r.get("arxiv_id") or r.get("paperclip_id"))]
    batches = json.loads(BATCHES.read_text()) if BATCHES.exists() else []
    done = screened_ids(stage, model) | pending_ids(batches)
    todo = [r for r in records if r["id"] not in done]
    if getattr(args, "gold", False):
        ids = {g["id"] for g in gold_rows() if not args.gold_set or g["set"] == args.gold_set}
        todo = [r for r in todo if r["id"] in ids]
    if getattr(args, "title_regex", None):
        pat = re.compile(args.title_regex, re.I)
        todo = [r for r in todo if pat.search(r["title"] or "")]
    if getattr(args, "queries", None):
        want = set(args.queries.split(","))
        todo = [r for r in todo if want & set(r["queries"])]
    if getattr(args, "ids_file", None):
        ids = set(Path(args.ids_file).read_text().split())
        todo = [r for r in todo if r["id"] in ids]
    if getattr(args, "limit", None):
        todo = todo[:args.limit]
    if stage == "fulltext":
        todo = with_excerpts(todo)
    return todo


def project(todo: list[dict], stage: str, model: str, tier: str, allow_over: bool) -> None:
    system = STAGES[stage]["system"]
    sys_tokens = costs.estimate_tokens(system)
    total = sum(sys_tokens + costs.estimate_tokens(record_text(r, stage)) + 20 for r in todo)
    cached_share = (sys_tokens * len(todo) / total) if sys_tokens >= 1024 and total else 0.0
    # Assume the cache misses on the first requests of each worker; 80% of the fixed prompt cached.
    costs.guard(f"screen-{stage}", model, tier, len(todo), total, STAGES[stage]["out_tokens"] * len(todo),
                cached_share=cached_share * 0.8, allow_over=allow_over)


def cmd_test(args) -> None:
    records = {r["id"]: r for r in read_jsonl(WORK / "records.jsonl")}
    model = args.model or STAGES[args.stage]["model"]
    c = client().with_options(timeout=900.0, max_retries=3)
    meter = costs.Meter(f"screen-{args.stage}", model, "flex", note="test")
    try:
        for rid in args.ids.split(","):
            r = records[rid]
            resp = c.chat.completions.create(**request_body(r, args.stage, model), service_tier="flex")
            meter.add(resp.usage, resp.service_tier)
            out = parse_choice(resp.choices[0].message.content)
            u = resp.usage
            cached = getattr(u.prompt_tokens_details, "cached_tokens", 0) if u.prompt_tokens_details else 0
            print(f"{rid} [{out['label']}/{out['exclude_reason']}] {out['name']!r} — {out['reason']}\n"
                  f"    {(r['title'] or '')[:100]}\n    tokens in={u.prompt_tokens} cached={cached} "
                  f"out={u.completion_tokens} tier={resp.service_tier}")
    finally:
        meter.save()


def call_flex(c: OpenAI, body: dict):
    """One Flex request, retried with backoff when Flex capacity is short. Stops on quota errors."""
    for attempt in range(8):
        try:
            return c.chat.completions.create(**body, service_tier="flex")
        except openai.RateLimitError as err:
            if "insufficient_quota" in str(err):
                raise
            time.sleep(min(300, 5 * 2 ** attempt) + random.random() * 3)
        except (openai.APITimeoutError, openai.APIConnectionError, openai.InternalServerError):
            time.sleep(min(300, 5 * 2 ** attempt) + random.random() * 3)
    raise RuntimeError("Flex request kept failing")


def cmd_flex(args) -> None:
    stage = args.stage
    model = args.model or STAGES[stage]["model"]
    todo = select(args, stage, model)
    if not todo:
        print("nothing to screen", file=sys.stderr)
        return
    project(todo, stage, model, "flex", args.allow_over)
    if args.dry_run:
        return
    c = client().with_options(timeout=900.0, max_retries=0)
    prompt = STAGES[stage]["prompt"]
    meter = costs.Meter(f"screen-{stage}", model, "flex", note=args.note or "")
    rows, failed = [], 0
    try:
        with ThreadPoolExecutor(args.workers) as pool:
            futures = {pool.submit(call_flex, c, request_body(r, stage, model)): r["id"] for r in todo}
            for i, fut in enumerate(as_completed(futures), 1):
                rid = futures[fut]
                try:
                    resp = fut.result()
                except openai.RateLimitError:
                    print("stopping: the OpenAI account is out of quota", file=sys.stderr)
                    for f in futures:
                        f.cancel()
                    break
                except Exception as err:  # a failed request stays unscreened; the next run picks it up
                    failed += 1
                    print(f"  {rid}: request failed ({type(err).__name__})", file=sys.stderr)
                    continue
                meter.add(resp.usage, resp.service_tier)
                rows.append({"id": rid, "model": model, "prompt": prompt, "stage": stage,
                             **parse_choice(resp.choices[0].message.content)})
                if len(rows) >= 200:
                    append_results(rows)
                    rows = []
                if i % 500 == 0 or i == len(futures):
                    print(f"  {i}/{len(futures)}  (${meter.cost():.2f} so far)", file=sys.stderr)
    finally:
        append_results(rows)
        meter.save()
        write_csv()
    if failed:
        print(f"{failed} requests failed; run the same command again to retry them", file=sys.stderr)


def is_keep(label: str) -> bool:
    return label in KEEP


def cmd_agree(args) -> None:
    """Compare one stage and model with the hand labels, and optionally with another model."""
    gold = {g["id"]: g for g in gold_rows() if not args.gold_set or g["set"] == args.gold_set}
    stage = args.stage
    model = args.model or STAGES[stage]["model"]

    def results(m: str) -> dict[str, dict]:
        out = {}
        for r in decisions():
            if r["stage"] == stage and r["model"] == m and r["prompt"] == STAGES[stage]["prompt"]:
                out[r["id"]] = r
        return out

    mine = results(model)
    ids = [i for i in gold if i in mine]
    if not ids:
        sys.exit(f"no {stage} results from {model} on the calibration set yet")
    # For the first pass, a gold borderline counts as keep (the full text decides it). For the strict
    # pass the same holds: the strict screener should keep what a careful reader can't rule out.
    gk = {i: is_keep(gold[i]["gold_label"]) for i in ids}
    mk = {i: is_keep(mine[i]["label"]) for i in ids}
    tp = sum(1 for i in ids if gk[i] and mk[i])
    fn = [i for i in ids if gk[i] and not mk[i]]
    fp = [i for i in ids if mk[i] and not gk[i]]
    n_keep = sum(gk.values())
    print(f"{stage} / {model}: {len(ids)} calibration records ({n_keep} gold keeps)")
    print(f"  keep/drop agreement {100 * (len(ids) - len(fn) - len(fp)) / len(ids):.1f}%")
    print(f"  recall of gold keeps {100 * tp / n_keep:.1f}% ({tp}/{n_keep})" if n_keep else "  no gold keeps")
    print(f"  precision {100 * tp / (tp + len(fp)):.1f}%" if tp + len(fp) else "  nothing kept")
    exact = sum(1 for i in ids if gold[i]["gold_label"] == mine[i]["label"])
    print(f"  same label {100 * exact / len(ids):.1f}%")
    for name, lst in (("missed (gold keep, model drop)", fn), ("extra (gold drop, model keep)", fp)):
        if lst:
            print(f"  {name}:")
            for i in lst:
                print(f"    {i} gold={gold[i]['gold_label']} model={mine[i]['label']}/{mine[i]['exclude_reason']}"
                      f" | {gold[i].get('title', '')[:80]}\n      model: {mine[i]['reason'][:160]}")
    if args.vs_model:
        other = results(args.vs_model)
        both = [i for i in ids if i in other]
        if both:
            same = sum(1 for i in both if is_keep(other[i]["label"]) == mk[i])
            print(f"  keep/drop agreement with {args.vs_model}: {100 * same / len(both):.1f}% on {len(both)}")


def cmd_submit(args) -> None:
    """Batch API fallback for when Flex capacity is short for a long time. Same price as Flex."""
    model = args.model or STAGES[args.stage]["model"]
    todo = select(args, args.stage, model)
    if not todo:
        print("nothing to screen", file=sys.stderr)
        return
    project(todo, args.stage, model, "batch", args.allow_over)
    batches = json.loads(BATCHES.read_text()) if BATCHES.exists() else []
    c = client()
    for i in range(0, len(todo), 5000):
        chunk = todo[i:i + 5000]
        path = WORK / f"screen_input_{int(time.time())}_{i}.jsonl"
        write_jsonl(path, [{"custom_id": r["id"], "method": "POST", "url": "/v1/chat/completions",
                            "body": request_body(r, args.stage, model)} for r in chunk])
        with path.open("rb") as f:
            file = c.files.create(file=f, purpose="batch")
        batch = c.batches.create(input_file_id=file.id, endpoint="/v1/chat/completions",
                                 completion_window="24h")
        batches.append({"batch_id": batch.id, "stage": args.stage, "model": model,
                        "prompt": STAGES[args.stage]["prompt"], "n": len(chunk), "input": path.name,
                        "collected": False})
        print(f"submitted {batch.id} with {len(chunk)} records", file=sys.stderr)
    BATCHES.write_text(json.dumps(batches, indent=2))


def cmd_collect(args) -> None:
    c = client()
    batches = json.loads(BATCHES.read_text()) if BATCHES.exists() else []
    pending = 0
    for b in batches:
        if b["collected"] or b.get("status") in FAILED:
            continue
        try:
            batch = c.batches.retrieve(b["batch_id"])
            counts = batch.request_counts
            print(f"{b['batch_id']}: {batch.status} "
                  f"({counts.completed}/{counts.total} done, {counts.failed} failed)", file=sys.stderr)
            if batch.status not in ("completed", *FAILED):
                pending += 1
                continue
            text = c.files.content(batch.output_file_id).text if batch.output_file_id else ""
        except openai.APIError as err:
            print(f"{b['batch_id']}: {type(err).__name__}, will retry", file=sys.stderr)
            pending += 1
            continue
        if batch.status != "completed":
            # Records that didn't finish become unscreened again; the next run picks them up.
            b["status"] = batch.status
            if not text:
                continue
        rows = []
        meter = costs.Meter(f"screen-{b['stage']}", b["model"], "batch", note=b["batch_id"])
        for line in text.splitlines():
            item = json.loads(line)
            resp = item["response"]
            if resp["status_code"] != 200:
                continue
            body = resp["body"]
            meter.add(body["usage"])
            rows.append({"id": item["custom_id"], "model": b["model"], "prompt": b["prompt"],
                         "stage": b["stage"], **parse_choice(body["choices"][0]["message"]["content"])})
        append_results(rows)
        meter.save()
        b["collected"] = True
        print(f"  collected {len(rows)} results", file=sys.stderr)
    BATCHES.write_text(json.dumps(batches, indent=2))
    write_csv()
    if pending:
        print(f"{pending} batch(es) still running", file=sys.stderr)
        sys.exit(2)


def write_csv() -> None:
    """search/screening.csv: every result for each record at each stage and model (the latest per
    stage, model and prompt), so the file can stand in for the work file on a fresh checkout and
    calibration runs of other models are kept. latest_decisions() picks the deciding row."""
    titles = {r["id"]: r["title"] for r in read_jsonl(WORK / "records.jsonl")}
    latest = {}
    for row in decisions():
        latest[(row["id"], row["stage"], row["model"], row.get("prompt", ""))] = row
    with (SEARCH / "screening.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "title", "label", "exclude_reason", "name",
                                          "reason", "stage", "model", "prompt"])
        w.writeheader()
        for key in sorted(latest):
            row = latest[key]
            w.writerow({"id": row["id"], "title": titles.get(row["id"]) or row.get("title", ""),
                        "label": row["label"], "exclude_reason": row["exclude_reason"], "name": row["name"],
                        "reason": row["reason"], "stage": row["stage"], "model": row["model"],
                        "prompt": row.get("prompt", "")})


def add_selection(p) -> None:
    p.add_argument("--stage", choices=STAGES, default="title_abstract")
    p.add_argument("--model")
    p.add_argument("--input", default=str(WORK / "records.jsonl"), type=Path)
    p.add_argument("--gold", action="store_true", help="only records in search/calibration.csv")
    p.add_argument("--gold-set", help="with --gold: only this calibration set (A or B)")
    p.add_argument("--title-regex", help="only records whose title matches (case-insensitive)")
    p.add_argument("--queries", help="only records found by these query ids (comma-separated)")
    p.add_argument("--ids-file", help="only the record ids in this file (whitespace-separated)")
    p.add_argument("--limit", type=int)
    p.add_argument("--rescue", nargs="*", default=[], choices=EXCLUDE_REASONS,
                   help="strict stage: also re-screen first-pass exclusions with these reasons")
    p.add_argument("--allow-over", action="store_true", help="run even if it passes the budget cap")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("test")
    t.add_argument("--ids", required=True)
    t.add_argument("--stage", choices=STAGES, default="title_abstract")
    t.add_argument("--model")
    fl = sub.add_parser("flex")
    add_selection(fl)
    fl.add_argument("--workers", type=int, default=16)
    fl.add_argument("--note", help="a note for the cost ledger")
    fl.add_argument("--dry-run", action="store_true", help="print the projected cost and stop")
    a = sub.add_parser("agree")
    a.add_argument("--stage", choices=STAGES, default="title_abstract")
    a.add_argument("--model")
    a.add_argument("--vs-model")
    a.add_argument("--gold-set")
    s = sub.add_parser("submit")
    add_selection(s)
    sub.add_parser("collect")
    args = parser.parse_args()
    {"test": cmd_test, "flex": cmd_flex, "agree": cmd_agree, "submit": cmd_submit,
     "collect": cmd_collect}[args.cmd](args)


if __name__ == "__main__":
    main()
