"""Hand-labelled samples for choosing and checking the screening models (docs/calibration.md).

Three sets, each labelled by Claude agents from the record text plus a quick look at the source when
the abstract is not enough:

- A: a stratified sample of all records, drawn before any screening. Measures the first pass's
  recall of real entries, so its prompt can be fixed before the full run.
- B: a sample of records the first pass kept. Compares candidate strict-stage models with the labels
  and with each other, so the cheaper model is used only if it is as good.
- C: a sample of excluded records: half from what the strict pass dropped, half from first-pass
  exclusions with the reasons where real entries hide (RISKY_REASONS; set A already measured the
  first pass on a sample of everything). Estimates the miss rate of each, so a reason with misses
  can be re-screened with `screen.py flex --stage strict --rescue <reason>`; any record labelled
  an entry here is sent on to extraction.

The labels live in search/calibration.csv (committed). `sample` adds unlabelled rows and writes the
labelling batches to search/work/calibration/<set>-bNN.jsonl; agents write their labels to
search/calibration/<set>-bNN.jsonl; `merge` folds those into search/calibration.csv.

Usage:
    uv run scripts/calibration.py sample --set A [--seed 7]
    uv run scripts/calibration.py sample --set B --n 200
    uv run scripts/calibration.py sample --set C --n 200
    uv run scripts/calibration.py merge
    uv run scripts/calibration.py status
"""

from __future__ import annotations

import argparse
import csv
import random
import re
import sys

from common import SEARCH, WORK, read_jsonl, write_jsonl
from screen import GOLD, KEEP, LABELS, latest_decisions, record_text

FIELDS = ["id", "set", "stratum", "title", "gold_label", "gold_reason", "checked_source", "labeler"]
LABEL_DIR = SEARCH / "calibration"
BATCH_DIR = WORK / "calibration"

# Set A strata: (name, how many, which records). LMIC and non-English records, citation anchors,
# task queries, dataset tracks and grey pages are oversampled, so real entries are common enough to
# measure recall and every record type is tried.
LMIC = re.compile(r"\b(Africa|African|India|Indian|Nigeria|Kenya|Ghana|Uganda|Ethiopia|Tanzania|Rwanda|"
                  r"Malawi|Zambia|Pakistan|Bangladesh|Nepal|Indonesia|Philippines|Vietnam|Brazil|Mexico|"
                  r"Latin America|Swahili|Hindi|Bengali|Yoruba|Hausa|Amharic|Urdu|low-resource|"
                  r"low- and middle-income|LMICs?|global south|developing countr|multilingual)", re.I)
TASK_QUERIES = {"oa-tutoring", "oa-grading", "oa-materials", "oa-teachers", "oa-frameworks",
                "pc-tutor-bench", "pc-tutoring-dialogue", "pc-socratic", "pc-misconception",
                "pc-remediation", "pc-simulated-student", "pc-tutor-framework", "pc-feedback-rubric"}
# First-pass exclusion reasons that set C samples: the ones a real entry is likeliest to be given
# (a release the abstract doesn't mention, a non-English dataset called training data, a method paper
# that also builds a test set). The others (not_education, out_of_scope_task, not_generative_ai,
# user_or_impact_study) were checked on set A's random and stratified samples.
RISKY_REASONS = {"study_no_release", "training_data", "model_or_method", "other"}

STRATA_A = [
    ("random", 60, lambda r: True),
    ("lmic_multilingual", 40, lambda r: bool(LMIC.search(f"{r['title'] or ''} {r['abstract'] or ''}"))),
    ("anchor_citations", 35, lambda r: any(q.startswith("cites-") for q in r["queries"])),
    ("task_queries", 35, lambda r: bool(TASK_QUERIES & set(r["queries"]))),
    ("datasets_repos", 30, lambda r: "hf_github" in r["tracks"]),
    ("grey", 15, lambda r: "grey" in r["tracks"]),
    ("survey_refs", 15, lambda r: r["tracks"] == ["survey_refs"]),
]


def load_gold() -> list[dict]:
    if not GOLD.exists():
        return []
    with GOLD.open(newline="") as f:
        return list(csv.DictReader(f))


def save_gold(rows: list[dict]) -> None:
    with GOLD.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def cmd_sample(args) -> None:
    rng = random.Random(args.seed)
    records = read_jsonl(WORK / "records.jsonl")
    gold = load_gold()
    taken = {g["id"] for g in gold}
    picked: list[tuple[str, dict]] = []

    def take(stratum: str, n: int, pool: list[dict]) -> None:
        pool = [r for r in pool if r["id"] not in taken]
        for r in rng.sample(pool, min(n, len(pool))):
            taken.add(r["id"])
            picked.append((stratum, r))

    if args.set == "A":
        for name, n, keep in STRATA_A:
            take(name, n, [r for r in records if keep(r)])
    else:
        decided = latest_decisions()
        if args.set == "B":
            pool = [r for r in records if decided.get(r["id"], {}).get("stage") == "title_abstract"
                    and decided[r["id"]]["label"] in KEEP]
            take("first_pass_keep", args.n, pool)
        else:
            first = [r for r in records if decided.get(r["id"], {}).get("stage") == "title_abstract"
                     and decided[r["id"]]["label"] == "exclude"
                     and decided[r["id"]]["exclude_reason"] in RISKY_REASONS]
            strict = [r for r in records if decided.get(r["id"], {}).get("stage") == "strict"
                      and decided[r["id"]]["label"] not in KEEP]
            take("first_pass_exclude_risky", args.n // 2, first)
            take("strict_exclude", args.n - args.n // 2, strict)

    if not picked:
        sys.exit("nothing to sample")
    gold += [{"id": r["id"], "set": args.set, "stratum": s, "title": (r["title"] or "")[:200],
              "gold_label": "", "gold_reason": "", "checked_source": "", "labeler": ""} for s, r in picked]
    save_gold(gold)
    rng.shuffle(picked)
    BATCH_DIR.mkdir(parents=True, exist_ok=True)
    n_batches = 0
    for i in range(0, len(picked), args.batch_size):
        chunk = picked[i:i + args.batch_size]
        name = f"{args.set}-b{i // args.batch_size:02d}"
        write_jsonl(BATCH_DIR / f"{name}.jsonl",
                    [{"id": r["id"], "url": r.get("url"), "doi": r.get("doi"), "arxiv_id": r.get("arxiv_id"),
                      "hf_ids": r.get("hf_ids"), "github_repos": r.get("github_repos"),
                      "text": record_text(r)} for _, r in chunk])
        n_batches += 1
    print(f"set {args.set}: {len(picked)} records in {n_batches} batches under search/work/calibration/",
          file=sys.stderr)


def cmd_merge(args) -> None:
    gold = load_gold()
    by_id = {g["id"]: g for g in gold}
    n = 0
    for path in sorted(LABEL_DIR.glob("*.jsonl")):
        for row in read_jsonl(path):
            g = by_id.get(row["id"])
            if g is None:
                print(f"{path.name}: {row['id']} is not in the calibration sample", file=sys.stderr)
                continue
            if row["gold_label"] not in LABELS:
                print(f"{path.name}: {row['id']} has unknown label {row['gold_label']!r}", file=sys.stderr)
                continue
            g.update(gold_label=row["gold_label"], gold_reason=row.get("gold_reason", ""),
                     checked_source=str(bool(row.get("checked_source"))).lower(), labeler=path.stem)
            n += 1
    save_gold(gold)
    print(f"merged {n} labels", file=sys.stderr)
    cmd_status(args)


def cmd_status(args) -> None:
    gold = load_gold()
    for s in sorted({g["set"] for g in gold}):
        rows = [g for g in gold if g["set"] == s]
        done = [g for g in rows if g["gold_label"]]
        keeps = sum(1 for g in done if g["gold_label"] in KEEP)
        print(f"set {s}: {len(done)}/{len(rows)} labelled, {keeps} labelled benchmark, framework or borderline")
    # A dedup merge can give a record a new ID; its label must then be moved by hand.
    ids = {r["id"] for r in read_jsonl(WORK / "records.jsonl")}
    for g in gold:
        if g["id"] not in ids:
            print(f"  label on an ID no longer in the records: {g['id']} ({g['title'][:70]})")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--set", choices=["A", "B", "C"], required=True)
    s.add_argument("--n", type=int, default=200)
    s.add_argument("--seed", type=int, default=7)
    s.add_argument("--batch-size", type=int, default=25)
    sub.add_parser("merge")
    sub.add_parser("status")
    args = parser.parse_args()
    {"sample": cmd_sample, "merge": cmd_merge, "status": cmd_status}[args.cmd](args)


if __name__ == "__main__":
    main()
