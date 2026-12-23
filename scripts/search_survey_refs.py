"""Survey-reference track: works cited by every record screened as a survey or review.

Runs after the first screening pass. New records go through dedup and the same
screening. Each run adds to the track's earlier output and never drops from it: a record found
through a survey stays found even if a later prompt no longer calls that source a survey.

Usage:
    uv run scripts/search_survey_refs.py
"""

from __future__ import annotations

import sys

from common import WORK, cached_get, load_queries, log_query, read_jsonl, write_jsonl
from screen import latest_decisions
from search_openalex import API, OpenAlex, to_record


def main() -> None:
    since_year = int(load_queries()["since"][:4])
    # Surveys as the chosen screening models decided (calibration runs of other models don't count).
    surveys = {rid for rid, row in latest_decisions().items() if row["label"] == "survey"}
    records = [r for r in read_jsonl(WORK / "records.jsonl") if r["id"] in surveys]
    oa = OpenAlex()

    # OpenAlex IDs for surveys found only on arXiv.
    for r in records:
        if not r["openalex_id"] and r["arxiv_id"]:
            try:
                w = cached_get("openalex", f"{API}/doi:10.48550/arxiv.{r['arxiv_id']}",
                               {"select": "id"}, secret_params=oa.secret)
                r["openalex_id"] = w["id"].rsplit("/", 1)[-1]
            except RuntimeError:
                pass
    ids = sorted({r["openalex_id"] for r in records if r["openalex_id"]})
    print(f"{len(surveys)} surveys, {len(ids)} found in OpenAlex", file=sys.stderr)

    refs = set()
    for i in range(0, len(ids), 50):
        body = oa.get({"filter": "openalex:" + "|".join(ids[i:i + 50]), "per-page": 50,
                       "select": "id,referenced_works"})
        for w in body["results"]:
            refs.update(x.rsplit("/", 1)[-1] for x in w.get("referenced_works") or [])
    # Works another track found. Works this track found on an earlier run are kept from its
    # output below rather than fetched again.
    known = {r["openalex_id"] for r in read_jsonl(WORK / "records.jsonl")
             if r["openalex_id"] and set(r["tracks"]) - {"survey_refs"}}
    new = sorted(refs - known)
    print(f"{len(refs)} referenced works, {len(new)} not already found", file=sys.stderr)

    out = WORK / "survey_refs.jsonl"
    hits = read_jsonl(out) if out.exists() else []
    have = {h["openalex_id"] for h in hits}
    new = [w for w in new if w not in have]
    print(f"{len(hits)} hits from earlier runs kept, {len(new)} works to fetch", file=sys.stderr)
    for i in range(0, len(new), 50):
        works = oa.fetch_all(f"openalex:{'|'.join(new[i:i + 50])},from_publication_date:{since_year}-01-01")
        hits += [to_record(w, "survey-refs", track="survey_refs") for w in works]
    log_query("survey_refs", "survey-refs", "openalex",
              f"references of {len(ids)} surveys (this run and earlier), published {since_year} or later", len(hits))
    write_jsonl(out, hits)
    print(f"wrote {len(hits)} hits to search/work/survey_refs.jsonl", file=sys.stderr)


if __name__ == "__main__":
    main()
