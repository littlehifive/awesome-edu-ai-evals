"""Cluster the pass-2 evaluation terms into candidate constructs (taxonomy step 1).

Embeds each term with its definition (OpenAI text-embedding-3-small through the
Batch API, at half the standard price; cached in search/work/term_embeddings.npz,
so re-runs embed only new text), clusters them by average-linkage cosine distance,
and writes:

- taxonomy/terms.jsonl: every term instance with its cluster;
- taxonomy/clusters.yaml: clusters by size, with the most common term names and
  sample definitions;
- search/work/cluster_digest.txt: a view of the clusters (multi-entry clusters in full,
  singletons one per line), and search/work/cluster_digest_compact.txt, a shorter one sized
  for the proposer and challenger agents.

Re-clustering renumbers the clusters, and taxonomy/decisions.md and the `clusters` lists in
constructs.yaml cite them by id. When only a few entries were added, run with --append: it adds
the terms that are not yet in taxonomy/terms.jsonl, with no cluster, and leaves the clusters
alone, so scripts/map_terms.py can map them.

The embedding batch usually finishes in minutes; the script waits up to --wait minutes for
it. If it is still running then, run the same command again later: the batch id is kept in
search/work/term_embeddings_batch.json and collected on the next run. The projected cost is
checked against the budget cap before submitting, and the spend is recorded in costs.csv.

Usage:
    uv run scripts/cluster_terms.py [--threshold 0.45] [--append] [--wait 60] [--allow-over]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter, defaultdict

import numpy as np
import yaml
from openai import OpenAI
from scipy.cluster.hierarchy import fcluster, linkage

import costs
from common import ROOT, WORK, load_env, load_yaml, write_jsonl

CACHE = WORK / "term_embeddings.npz"
BATCH = WORK / "term_embeddings_batch.json"
MODEL = "text-embedding-3-small"
CHUNK = 500  # texts per request in the batch


def collect_terms() -> list[dict]:
    rows = []
    for path in sorted((ROOT / "terms").glob("*.yaml")):
        doc = load_yaml(path.read_text()) or {}
        for t in doc.get("terms") or []:
            rows.append({"entry": path.stem, "term": str(t["term"]).strip(), "level": t.get("level"),
                         "parent": t.get("parent"), "definition": str(t.get("definition") or "").strip(),
                         "verbatim": t.get("definition_verbatim", True)})
    return rows


def text_of(r: dict) -> str:
    return f"{r['term']}. {r['definition'][:400]}"


def submit(client: OpenAI, todo: list[tuple[str, str]], allow_over: bool) -> dict:
    """One Batch API job for the texts not yet embedded; returns its state, also saved to BATCH."""
    chunks = [todo[i:i + CHUNK] for i in range(0, len(todo), CHUNK)]
    costs.guard("cluster_terms", MODEL, "batch", len(chunks), sum(costs.estimate_tokens(t) for _, t in todo), 0,
                allow_over=allow_over)
    path = WORK / f"term_embeddings_input_{int(time.time())}.jsonl"
    write_jsonl(path, [{"custom_id": f"c{n}", "method": "POST", "url": "/v1/embeddings",
                        "body": {"model": MODEL, "input": [t for _, t in chunk]}} for n, chunk in enumerate(chunks)])
    with path.open("rb") as f:
        file = client.files.create(file=f, purpose="batch")
    batch = client.batches.create(input_file_id=file.id, endpoint="/v1/embeddings", completion_window="24h")
    state = {"batch_id": batch.id, "keys": {f"c{n}": [k for k, _ in chunk] for n, chunk in enumerate(chunks)}}
    BATCH.write_text(json.dumps(state))
    print(f"submitted embedding batch {batch.id}: {len(todo)} texts in {len(chunks)} requests", file=sys.stderr)
    return state


def collect_batch(client: OpenAI, state: dict, wait_minutes: float) -> dict[str, np.ndarray] | None:
    """Wait for the batch and return its vectors by text key; None if it is still running."""
    deadline = time.time() + wait_minutes * 60
    while True:
        batch = client.batches.retrieve(state["batch_id"])
        if batch.status in ("completed", "failed", "expired", "cancelled") or time.time() > deadline:
            break
        time.sleep(20)
    if batch.status not in ("completed", "failed", "expired", "cancelled"):
        return None
    out, meter = {}, costs.Meter("cluster_terms", MODEL, "batch", note=state["batch_id"])
    text = client.files.content(batch.output_file_id).text if batch.output_file_id else ""
    for line in text.splitlines():
        item = json.loads(line)
        resp = item["response"]
        if resp["status_code"] != 200:
            continue
        meter.add(resp["body"]["usage"])
        keys = state["keys"][item["custom_id"]]
        for d in resp["body"]["data"]:
            out[keys[d["index"]]] = np.array(d["embedding"], dtype=np.float32)
    meter.save()
    BATCH.unlink()
    if batch.status != "completed":
        print(f"embedding batch {state['batch_id']} {batch.status}; {len(out)} texts embedded", file=sys.stderr)
    return out


def embed(texts: list[str], wait_minutes: float, allow_over: bool) -> np.ndarray:
    cache = {}
    if CACHE.exists():
        z = np.load(CACHE, allow_pickle=False)
        cache = dict(zip(z["keys"].tolist(), z["vecs"]))
    keys = [hashlib.sha1(t.encode()).hexdigest() for t in texts]
    todo = sorted({k: t for k, t in zip(keys, texts) if k not in cache}.items())
    if todo:
        load_env()
        client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        state = json.loads(BATCH.read_text()) if BATCH.exists() else None
        for _ in range(2):  # a batch left by an earlier run first, then one for whatever it didn't cover
            if state is None:
                todo = [(k, t) for k, t in todo if k not in cache]
                if not todo:
                    break
                state = submit(client, todo, allow_over)
            got = collect_batch(client, state, wait_minutes)
            if got is None:
                sys.exit(f"embedding batch {state['batch_id']} is still running; run the same command again later")
            cache.update(got)
            np.savez(CACHE, keys=np.array(list(cache)), vecs=np.stack(list(cache.values())))
            print(f"embedded {len(got)} new texts", file=sys.stderr)
            state = None
    missing = sum(k not in cache for k in keys)
    if missing:
        sys.exit(f"{missing} texts have no embedding (the batch failed for them); run again to retry")
    return np.stack([cache[k] for k in keys])


def write_digest(clusters: list[dict]) -> None:
    lines = ["# Cluster digest: clusters spanning 2+ entries (names, 2 definitions); singletons one per line.", ""]
    for c in clusters:
        if c["entries"] >= 2:
            lines.append(f"{c['id']} | {c['entries']} entries, {c['terms']} terms | " + "; ".join(c["names"]))
            lines += ["    - " + d for d in c["sample_definitions"][:2]]
    lines += ["", "## Singleton clusters (id | names)", ""]
    lines += [f"{c['id']} | " + "; ".join(c["names"][:3]) for c in clusters if c["entries"] < 2]
    (WORK / "cluster_digest.txt").write_text("\n".join(lines) + "\n")
    # A compact view sized for one agent's reading: detail only for clusters spanning 3+ entries.
    lines = ["# Compact cluster digest. Clusters spanning 3+ entries: names and two short definitions. "
             "2-entry clusters: names. Singletons: first name. Full detail: taxonomy/clusters.yaml, "
             "taxonomy/terms.jsonl (grep the cluster id).", ""]
    for c in clusters:
        if c["entries"] >= 3:
            lines.append(f"{c['id']} | {c['entries']} entries, {c['terms']} terms | " + "; ".join(c["names"][:8]))
            lines += ["    - " + d[:170] for d in c["sample_definitions"][:2]]
    lines += ["", "## 2-entry clusters (id | names)", ""]
    lines += [f"{c['id']} | " + "; ".join(c["names"][:4]) for c in clusters if c["entries"] == 2]
    lines += ["", "## Singletons (id | name)", ""]
    lines += [f"{c['id']} | {c['names'][0]}" for c in clusters if c["entries"] < 2]
    (WORK / "cluster_digest_compact.txt").write_text("\n".join(lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--threshold", type=float, default=0.45)
    parser.add_argument("--append", action="store_true",
                        help="add terms missing from taxonomy/terms.jsonl without re-clustering")
    parser.add_argument("--wait", type=float, default=60, help="minutes to wait for the embedding batch")
    parser.add_argument("--allow-over", action="store_true", help="run even if it passes the budget cap")
    args = parser.parse_args()

    rows = collect_terms()
    if args.append:
        path = ROOT / "taxonomy" / "terms.jsonl"
        have = {(r["entry"], r["term"]) for r in map(json.loads, path.read_text().splitlines())}
        new = [r for r in rows if (r["entry"], r["term"]) not in have]
        with path.open("a") as f:
            for r in new:
                f.write(json.dumps({**r, "cluster": None}, ensure_ascii=False) + "\n")
        print(f"appended {len(new)} terms from {len({r['entry'] for r in new})} entries; clusters unchanged",
              file=sys.stderr)
        return
    X = embed([text_of(r) for r in rows], args.wait, args.allow_over)
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    labels = fcluster(linkage(X, method="average", metric="cosine"), t=args.threshold, criterion="distance")

    groups = defaultdict(list)
    for r, lab in zip(rows, labels):
        groups[int(lab)].append(r)
    ordered = sorted(groups.values(), key=lambda g: (-len({r["entry"] for r in g}), -len(g)))
    clusters, out_rows = [], []
    for i, g in enumerate(ordered, 1):
        cid = f"k{i:03d}"
        names = Counter(r["term"] for r in g)
        defs = [r for r in g if r["definition"] and r["verbatim"]] or [r for r in g if r["definition"]]
        clusters.append({
            "id": cid, "terms": len(g), "entries": len({r["entry"] for r in g}),
            "names": [n for n, _ in names.most_common(10)],
            "sample_definitions": [f"{r['term']} ({r['entry']}): {r['definition'][:220]}" for r in defs[:3]],
        })
        out_rows += [{**r, "cluster": cid} for r in g]

    tax = ROOT / "taxonomy"
    tax.mkdir(exist_ok=True)
    with (tax / "terms.jsonl").open("w") as f:
        for r in out_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    header = (f"# Generated by scripts/cluster_terms.py (threshold {args.threshold}): {len(rows)} terms from "
              f"{len({r['entry'] for r in rows})} entries in {len(clusters)} clusters, largest first.\n")
    (tax / "clusters.yaml").write_text(header + yaml.safe_dump(clusters, sort_keys=False, allow_unicode=True, width=140))
    write_digest(clusters)
    sizes = Counter(min(c["entries"], 10) for c in clusters)
    print(f"{len(rows)} terms -> {len(clusters)} clusters; clusters by entry count (10 = 10+): "
          f"{sorted(sizes.items())}", file=sys.stderr)


if __name__ == "__main__":
    main()
