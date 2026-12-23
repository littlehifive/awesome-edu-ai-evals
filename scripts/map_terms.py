"""Map every pass-2 term to taxonomy constructs (taxonomy step 5).

Sends terms in groups of 25 to an OpenAI model with the construct list
(taxonomy/constructs.yaml) and asks, for each term, which constructs it
measures and how closely: same, narrower, broader, or partial. Mappings to a
contested construct are marked contested. Writes the `mappings` list back into
taxonomy/constructs.yaml together with a `mapping_key` naming the constructs and
model they came from.

Re-runs send only the terms that have no mapping yet, so adding entries costs a
few requests. Terms that mapped to nothing are sent again each run (the raw cache
answers them locally). A change to the constructs, the prompt or the model changes
the key and re-maps every term, as does --all.

Requests run on the Flex tier (batch prices) and are retried when Flex capacity is
short; nothing runs at the standard price. The run's projected cost is checked
against the budget cap first, and its spend is recorded in costs.csv
(scripts/costs.py). A group whose request fails stays unmapped; run again.

Usage:
    uv run scripts/map_terms.py [--model gpt-6.1-sol] [--workers 12] [--all] [--dry-run] [--allow-over]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import yaml
from openai import OpenAI

import costs
from common import ROOT, cache_get, cache_put, load_env, read_jsonl
from screen import call_flex

TAX = ROOT / "taxonomy"
RELS = ["same", "narrower", "broader", "partial"]
OUT_TOKENS = 1200  # per group of 25 terms, reasoning included, for the cost projection

SCHEMA = {
    "type": "object",
    "properties": {"mappings": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "n": {"type": "integer"},
            "constructs": {"type": "array", "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "relationship": {"type": "string", "enum": RELS}},
                "required": ["id", "relationship"], "additionalProperties": False}},
        },
        "required": ["n", "constructs"], "additionalProperties": False}}},
    "required": ["mappings"], "additionalProperties": False,
}


def system_prompt(constructs: list[dict]) -> str:
    lines = [f"- {c['id']}: {c['name']}. {c['definition']}" for c in constructs]
    return ("You map evaluation terms from benchmarks and evaluation frameworks for generative AI in education to a "
            "taxonomy of constructs "
            "(qualities of a model's output or behavior that evaluations judge).\n\nConstructs:\n" + "\n".join(lines) +
            "\n\nFor each numbered term, give the one construct it measures, or two if it clearly measures both. "
            "relationship: same (the term measures the construct as defined), narrower (one part of it), broader "
            "(the construct plus more), partial (overlaps but is not contained either way). If no construct fits, "
            "return an empty list. Use only construct ids from the list.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="gpt-6.1-sol")
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--all", action="store_true", help="map every term again, not only the new ones")
    parser.add_argument("--dry-run", action="store_true", help="print the projected cost and stop")
    parser.add_argument("--allow-over", action="store_true", help="run even if it passes the budget cap")
    args = parser.parse_args()

    doc = yaml.safe_load((TAX / "constructs.yaml").read_text())
    constructs = doc["constructs"]
    valid = {c["id"] for c in constructs}
    contested = {c["id"] for c in constructs if c.get("status") == "contested"}
    # skip terms whose terms file was removed (merged or dropped entries) since clustering
    present = {p.stem for p in (ROOT / "terms").glob("*.yaml")}
    terms = [t for t in read_jsonl(TAX / "terms.jsonl") if t["entry"] in present]
    system = system_prompt(constructs)
    sys_key = hashlib.sha1((args.model + system).encode()).hexdigest()[:12]

    old = doc.get("mappings") or []
    todo, kept = terms, []
    if not args.all and doc.get("mapping_key") == sys_key:
        have = {(m["entry"], m["term"]) for m in old}
        current = {(t["entry"], t["term"]) for t in terms}
        kept = [m for m in old if (m["entry"], m["term"]) in current]
        todo = [t for t in terms if (t["entry"], t["term"]) not in have]
    elif old:
        print("constructs or model changed since the last run: mapping every term again", file=sys.stderr)
    print(f"{len(todo)} terms to map, {len(kept)} mappings kept", file=sys.stderr)
    groups = [todo[i:i + 25] for i in range(0, len(todo), 25)]

    def body_of(group: list[dict]) -> str:
        return "\n".join(f"{n}. {t['term']} ({t['entry']}): {t['definition'][:300]}" for n, t in enumerate(group, 1))

    def key_of(body: str) -> str:
        return f"{sys_key}:{hashlib.sha1(body.encode()).hexdigest()}"

    # Only groups the raw cache can't answer cost anything.
    sends = [body_of(g) for g in groups if cache_get("map_terms", key_of(body_of(g))) is None]
    sys_tokens = costs.estimate_tokens(system)
    total = sum(sys_tokens + costs.estimate_tokens(b) for b in sends)
    cached_share = (sys_tokens * len(sends) / total) if sys_tokens >= 1024 and total else 0.0
    costs.guard("map_terms", args.model, "flex", len(sends), total, OUT_TOKENS * len(sends),
                cached_share=cached_share * 0.8, allow_over=args.allow_over)
    if args.dry_run:
        return
    load_env()
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"]).with_options(timeout=900.0, max_retries=0)
    meter = costs.Meter("map_terms", args.model, "flex")

    def run(group: list[dict]) -> tuple[list[dict], object, str | None]:
        """The group's mappings, plus the usage and served tier of the request (None when cached or failed)."""
        body = body_of(group)
        key = key_of(body)
        cached = cache_get("map_terms", key)
        usage = tier = None
        if cached is None:
            try:
                resp = call_flex(client, {
                    "model": args.model, "reasoning_effort": "low",
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": body}],
                    "response_format": {"type": "json_schema",
                                        "json_schema": {"name": "map", "strict": True, "schema": SCHEMA}},
                    "prompt_cache_key": f"map-terms-{sys_key}"})
            except Exception as err:  # the group stays unmapped; the next run sends it again
                print(f"  a group of {len(group)} terms failed ({type(err).__name__})", file=sys.stderr)
                return [], None, None
            usage, tier = resp.usage, resp.service_tier
            try:
                cached = json.loads(resp.choices[0].message.content)["mappings"]
            except (json.JSONDecodeError, KeyError, TypeError):
                return [], usage, tier
            cache_put("map_terms", key, cached)
        out = []
        for m in cached:
            if not 1 <= m["n"] <= len(group):
                continue
            t = group[m["n"] - 1]
            for c in m["constructs"]:
                if c["id"] in valid:
                    out.append({"entry": t["entry"], "term": t["term"], "construct": c["id"],
                                "relationship": c["relationship"],
                                "status": "contested" if c["id"] in contested else "agreed"})
        return out, usage, tier

    mappings = list(kept)
    try:
        with ThreadPoolExecutor(args.workers) as pool:
            for out, usage, tier in pool.map(run, groups):
                mappings += out
                if usage is not None:
                    meter.add(usage, tier)
    finally:
        meter.save()
    doc.pop("mappings", None)
    doc["mapping_key"] = sys_key
    doc["mappings"] = mappings
    (TAX / "constructs.yaml").write_text(
        yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=140))
    mapped = {(m["entry"], m["term"]) for m in mappings}
    print(f"{len(terms)} terms, {len(mapped)} mapped ({len(mappings)} mappings), "
          f"{len(terms) - len(mapped)} unmapped", file=sys.stderr)


if __name__ == "__main__":
    main()
