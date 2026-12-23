"""Grey-literature track: turn the finds of the grey-literature sweep into search records.

Claude agents sweep the organizations and web queries in search/queries.yaml (`grey`), following
docs/grey.md. Each agent appends what it found to search/grey/finds-<batch>.jsonl and one line per
organization or query it covered to search/grey/log-<batch>.jsonl. Both are committed, so the sweep
is never repeated. This script reads them, writes search/work/grey.jsonl in the common record shape
for dedup.py, and logs each organization or query in search/log.csv.

A find is a page that describes an evaluation: a blog post, report, program page or competition
page. Its "abstract" is the agent's short description of the evaluation followed by a verbatim
excerpt, so screening sees the same kind of text it sees for papers.

Usage:
    uv run scripts/search_grey.py
"""

from __future__ import annotations

import sys

from common import SEARCH, WORK, log_query, new_record, read_jsonl, write_jsonl

GREY = SEARCH / "grey"


def main() -> None:
    finds, logs = [], []
    for path in sorted(GREY.glob("finds-*.jsonl")):
        finds += read_jsonl(path)
    for path in sorted(GREY.glob("log-*.jsonl")):
        logs += read_jsonl(path)

    records = []
    for f in finds:
        abstract = (f.get("description") or "").strip()
        if f.get("excerpt"):
            abstract += "\nExcerpt from the page: " + f["excerpt"].strip()
        records.append(new_record(
            "grey", f["query_id"],
            title=f.get("title"),
            abstract=abstract[:3000] or None,
            year=f.get("year"),
            doi=f.get("doi"),
            arxiv_id=f.get("arxiv_id"),
            hf_id=f.get("hf_id"),
            github_repo=(f.get("github_repo") or "").lower() or None,
            url=f["url"],
            venue=f.get("org"),
            type="web page",
        ))

    for row in logs:
        n = sum(1 for f in finds if f["query_id"] == row["query_id"])
        log_query("grey", row["query_id"], row.get("kind", "web"), row.get("target", ""), n)

    write_jsonl(WORK / "grey.jsonl", records)
    covered = {row["query_id"] for row in logs}
    print(f"{len(records)} finds from {len(covered)} organizations and queries "
          f"-> search/work/grey.jsonl", file=sys.stderr)


if __name__ == "__main__":
    main()
