"""arXiv track: exhaustive boolean searches of arXiv abstracts through arXiv's own API.

paperclip, the health catalog's full-text search, now allows 30 searches a day. arXiv's API has
no daily cap and returns every match of a boolean query rather than the top hundred of a semantic
one, so this track takes arXiv coverage. arXiv stems terms (tutor matches tutoring) but has no
wildcards. Queries and their term lists live in search/queries.yaml (`arxiv`).

Each query combines term lists: `all` lists must each match the abstract, `title` lists must
match the title, `not` lists must not match the abstract. Every query is limited to papers
submitted since `since`.

Usage:
    uv run scripts/search_arxiv.py [--count]     # --count prints hit counts only
"""

from __future__ import annotations

import argparse
import re
import sys
import time
import xml.etree.ElementTree as ET

import requests

from common import WORK, cache_get, cache_put, load_queries, log_query, new_record, write_jsonl

API = "https://export.arxiv.org/api/query"
NS = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom",
      "os": "http://a9.com/-/spec/opensearch/1.1/"}
UA = {"User-Agent": "awesome-edu-ai-evals/0.1 (catalog build)"}


def ors(field: str, terms: list[str]) -> str:
    return "(" + " OR ".join(f'{field}:"{t}"' if re.search(r"[\s-]", t) else f"{field}:{t}" for t in terms) + ")"


def build(q: dict, lists: dict, since: str) -> str:
    parts = [ors("abs", lists[n]) for n in q.get("all", [])] + [ors("ti", lists[n]) for n in q.get("title", [])]
    query = " AND ".join(parts)
    for n in q.get("not", []):
        query += f" ANDNOT {ors('abs', lists[n])}"
    return f"{query} AND submittedDate:[{since.replace('-', '')}0000 TO 209912312359]"


def fetch(query: str, start: int, size: int) -> str:
    key = f"{query}|{start}|{size}"
    text = cache_get("arxiv", key)
    if text is not None:
        return text
    for attempt in range(5):
        r = requests.get(API, params={"search_query": query, "start": start, "max_results": size,
                                      "sortBy": "submittedDate", "sortOrder": "ascending"},
                         headers=UA, timeout=120)
        time.sleep(3)  # arXiv asks for one request every three seconds
        # arXiv sometimes returns an empty page mid-result; retry those too.
        if r.ok and (start == 0 or "<entry>" in r.text):
            cache_put("arxiv", key, r.text)
            return r.text
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"arXiv API kept failing at start={start} for {query[:120]}")


def total(text: str) -> int:
    node = ET.fromstring(text).find("os:totalResults", NS)
    return int(node.text) if node is not None else 0


def parse(text: str) -> list[dict]:
    out = []
    for e in ET.fromstring(text).findall("a:entry", NS):
        abs_url = (e.findtext("a:id", "", NS) or "").strip()
        m = re.search(r"abs/(.+?)(v\d+)?$", abs_url)
        if not m:
            continue
        out.append({
            "arxiv_id": m.group(1),
            "title": re.sub(r"\s+", " ", e.findtext("a:title", "", NS)).strip(),
            "abstract": re.sub(r"\s+", " ", e.findtext("a:summary", "", NS)).strip(),
            "year": int((e.findtext("a:published", "", NS) or "0000")[:4]) or None,
            "doi": e.findtext("arxiv:doi", None, NS),
            "venue": e.findtext("arxiv:journal_ref", None, NS),
            "authors": ", ".join(a.findtext("a:name", "", NS) for a in e.findall("a:author", NS))[:500],
        })
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", action="store_true")
    args = parser.parse_args()
    cfg = load_queries()
    ax = cfg["arxiv"]
    size = ax.get("page_size", 500)

    records = []
    for q in ax["queries"]:
        query = build(q, ax["lists"], cfg["since"])
        first = fetch(query, 0, 1 if args.count else size)
        n = total(first)
        if args.count:
            print(f"{q['id']:<22} {n:>6}")
            continue
        hits = parse(first)
        for start in range(size, n, size):
            hits += parse(fetch(query, start, size))
        seen = set()
        for h in hits:
            if h["arxiv_id"] in seen:
                continue
            seen.add(h["arxiv_id"])
            records.append(new_record("arxiv", q["id"], url=f"https://arxiv.org/abs/{h['arxiv_id']}",
                                      type="preprint", **h))
        log_query("arxiv", q["id"], "arxiv_api", query, len(seen))
        print(f"{q['id']:<22} {n:>6} found {len(seen):>6} parsed", file=sys.stderr)
    if not args.count:
        write_jsonl(WORK / "arxiv.jsonl", records)
        print(f"wrote {len(records)} hits to search/work/arxiv.jsonl", file=sys.stderr)


if __name__ == "__main__":
    main()
