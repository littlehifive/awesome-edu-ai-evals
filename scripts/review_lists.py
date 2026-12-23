"""Split entries and exclusions that need a second look into review lists for the review agents.

An entry needs review if its confidence is low, its full text wasn't read, it
has no paper link (a dataset, repo or page only), its notes call its scope
borderline, or the extraction agent set needs_review on it. An excluded
candidate needs review if the extraction agent set needs_review on it. Either
is listed only if no review log covers it yet.

Items that rest on thin evidence (low confidence, full text not read, or no paper
link) go to deep lists, search/work/review/rv-XX.txt, of --size items. The rest
(flagged entries with full text and a paper, and flagged exclusions) go to quick
lists, search/work/review/rq-XX.txt, of --quick-size items. One line per item: an
entry ID, or "cid <candidate id>" for an exclusion. Lists are numbered after any
already there.

Usage:
    uv run scripts/review_lists.py [--size 20] [--quick-size 40]
"""

from __future__ import annotations

import argparse
import re
import sys

from common import SEARCH, WORK, read_jsonl
from validate import load_entries

FLAG = re.compile(r"borderline|out of scope|out_of_scope|edge of scope|one-off|may not belong", re.I)


def thin(e: dict) -> bool:
    p, links = e["provenance"], e.get("links") or {}
    return (p["confidence"] == "low" or not p.get("read_full_text")
            or not any(links.get(k) for k in ("paper", "doi", "arxiv")))


def needs_review(e: dict) -> bool:
    return thin(e) or bool(FLAG.search(e["provenance"].get("notes") or ""))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", type=int, default=20)
    parser.add_argument("--quick-size", type=int, default=40)
    args = parser.parse_args()

    entries = load_entries([])
    review_rows = [row for p in (SEARCH / "extraction").glob("review-*.jsonl") for row in read_jsonl(p)]
    reviewed = {row.get("entry_id") for row in review_rows} | {f"cid {row['cid']}" for row in review_rows if row.get("cid")}
    flagged = [row for p in sorted((SEARCH / "extraction").glob("r*-b*.jsonl")) for row in read_jsonl(p)
               if row.get("needs_review")]
    flagged_entries = {row["entry_id"] for row in flagged if row.get("decision") in ("entry", "merged")}
    picked = sorted(k for k, e in entries.items() if (needs_review(e) or k in flagged_entries) and k not in reviewed)
    deep = [k for k in picked if thin(entries[k])]
    quick = [k for k in picked if not thin(entries[k])]
    quick += sorted({f"cid {row['cid']}" for row in flagged if row.get("decision") == "exclude"} - reviewed)
    out = WORK / "review"
    out.mkdir(exist_ok=True)
    for prefix, items, size in (("rv", deep, args.size), ("rq", quick, args.quick_size)):
        start = len(list(out.glob(f"{prefix}-*.txt")))  # earlier lists stay; new ones are numbered after them
        for i in range(0, len(items), size):
            (out / f"{prefix}-{start + i // size:02d}.txt").write_text("\n".join(items[i:i + size]) + "\n")
    n_cids = sum(1 for x in quick if x.startswith("cid "))
    print(f"deep: {len(deep)} entries -> {-(-len(deep) // args.size)} rv lists; quick: {len(quick) - n_cids} entries "
          f"and {n_cids} exclusions -> {-(-len(quick) // args.quick_size)} rq lists (of {len(entries)} entries)",
          file=sys.stderr)


if __name__ == "__main__":
    main()
