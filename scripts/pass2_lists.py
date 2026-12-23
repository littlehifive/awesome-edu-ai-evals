"""Split entries that need pass-2 term extraction into lists for the term agents.

An entry needs pass 2 if it is an evaluation framework or is scored by an LLM
judge, expert rating, simulated dialogue, or real-user data, and has no file in
terms/ yet. Benchmarks scored only by exact match get terms from terms_mcq.py.
Benchmarks scored only by automatic metrics (with or without exact match) go in
their own lists, p2m-XXX.txt, which are larger because their terms are just the
named metrics. Writes search/work/pass2/p2-XXX.txt and p2m-XXX.txt (one entry ID
per line), numbered after any lists already there.

Usage:
    uv run scripts/pass2_lists.py [--size 15] [--metric-size 30]
"""

from __future__ import annotations

import argparse
import sys

from common import ROOT, WORK
from validate import load_entries

JUDGED = {"rubric_llm_judge", "trained_scorer", "educator_rating", "annotator_rating", "simulated_learner",
          "human_role_play", "real_user_data"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", type=int, default=15)
    parser.add_argument("--metric-size", type=int, default=30)
    args = parser.parse_args()

    done = {p.stem for p in (ROOT / "terms").glob("*.yaml")}
    out = WORK / "pass2"
    out.mkdir(parents=True, exist_ok=True)
    listed = {line.strip() for p in out.glob("p2*-*.txt") for line in p.read_text().split() if line.strip()}
    todo = {k: e for k, e in load_entries([]).items() if k not in done and k not in listed}
    judged = sorted(k for k, e in todo.items()
                    if e["kind"] == "eval_framework" or set(e["facets"]["eval_methods"]) & JUDGED)
    metric = sorted(k for k, e in todo.items() if k not in judged
                    and "automatic_metric" in e["facets"]["eval_methods"])
    for prefix, picked, size in (("p2", judged, args.size), ("p2m", metric, args.metric_size)):
        start = len(list(out.glob(f"{prefix}-*.txt")))
        for i in range(0, len(picked), size):
            (out / f"{prefix}-{start + i // size:03d}.txt").write_text("\n".join(picked[i:i + size]) + "\n")
        print(f"{prefix}: {len(picked)} entries -> {-(-len(picked) // size)} new lists", file=sys.stderr)


if __name__ == "__main__":
    main()
