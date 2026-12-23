"""Validate entries/*.yaml and terms/*.yaml against their schemas, plus checks the schemas can't express.

Usage:
    uv run scripts/validate.py
"""

from __future__ import annotations

import csv
import json
import sys

import yaml
from jsonschema import Draft202012Validator

from common import ROOT, load_yaml


def load_entries(errors: list[str] | None = None) -> dict[str, dict]:
    """Parse entries/*.yaml. Files that aren't valid YAML are reported in `errors` (or raise)."""
    entries = {}
    for path in sorted((ROOT / "entries").glob("*.yaml")):
        try:
            entries[path.stem] = load_yaml(path.read_text())
        except yaml.YAMLError as err:
            if errors is None:
                raise
            mark = getattr(err, "problem_mark", None)
            where = f" at line {mark.line + 1}" if mark else ""
            errors.append(f"{path.stem}: invalid YAML{where}; quote strings that contain ': ' or ' #'")
    return entries


# North America, Western Europe and Australasia: items from elsewhere make an entry regional (schema/README.md).
WESTERN = {"USA", "CAN", "GBR", "IRL", "FRA", "DEU", "NLD", "BEL", "LUX", "CHE", "AUT", "ESP", "PRT", "ITA", "DNK",
           "NOR", "SWE", "FIN", "ISL", "AUS", "NZL", "MLT", "MCO", "LIE", "AND", "SMR"}


def regional(geo: dict) -> bool:
    """True when an entry's items are in a language other than English or come from outside WESTERN."""
    langs = [x for x in geo.get("item_languages") or [] if x not in ("English", "UNKNOWN")]
    places = [x for x in geo.get("item_origin_countries") or [] if x not in WESTERN | {"UNKNOWN", "GLOBAL"}]
    return bool(langs or places)


def main() -> int:
    schema = json.loads((ROOT / "schema" / "entry.schema.json").read_text())
    validator = Draft202012Validator(schema)
    with (ROOT / "data" / "countries.csv").open() as f:
        countries = {row["iso3"] for row in csv.DictReader(f)} | {"GLOBAL", "UNKNOWN"}

    errors = []
    entries = load_entries(errors)
    names, owners = {}, {}
    for stem, e in entries.items():
        for err in validator.iter_errors(e):
            loc = "/".join(str(p) for p in err.absolute_path) or "(root)"
            errors.append(f"{stem}: {loc}: {err.message}")
        if not isinstance(e, dict):
            continue
        if e.get("id") != stem:
            errors.append(f"{stem}: id {e.get('id')!r} does not match the file name")
        geo = e.get("geography") or {}
        codes = (geo.get("item_origin_countries", []) + geo.get("rater_countries", [])
                 + geo.get("lead_institution_countries", [])
                 + [c for s in geo.get("subsets", []) for c in s.get("countries", [])])
        for code in codes:
            if code not in countries:
                errors.append(f"{stem}: unknown country code {code!r}")
        for parent in e.get("adapted_from", []):
            if parent not in entries:
                errors.append(f"{stem}: adapted_from {parent!r} is not an entry")
        if e.get("kind") == "eval_framework" and e.get("readme_section") != "frameworks":
            errors.append(f"{stem}: eval_framework entries go in readme_section 'frameworks'")
        if e.get("readme_section") in ("knowledge_exam", "learner_qa") and regional(geo):
            errors.append(f"{stem}: items are not English or come from outside North America, Western Europe and "
                          "Australia, so readme_section is 'multilingual_regional' (it comes first in the order)")
        facets = e.get("facets") or {}
        if "any_subject" in (facets.get("subjects") or []) and len(facets["subjects"]) > 1:
            errors.append(f"{stem}: 'any_subject' means no particular subject; don't list others with it")
        if "unspecified" in (facets.get("education_levels") or []) and len(facets["education_levels"]) > 1:
            errors.append(f"{stem}: 'unspecified' education level can't be combined with other levels")
        if (e.get("origin") or {}).get("venue") == "grey_literature" and not (
                (e.get("links") or {}).get("report") or (e.get("links") or {}).get("website")):
            errors.append(f"{stem}: a grey-literature entry needs links.report or links.website")
        key = (e.get("name") or "").lower()
        if key in names:
            errors.append(f"{stem}: same name as {names[key]}")
        names[key] = stem
        # Two entries sharing a paper or dataset are usually one benchmark written twice.
        links = e.get("links") or {}
        for kind in ("doi", "arxiv", "report"):
            if links.get(kind):
                owners.setdefault(f"{kind}:{str(links[kind]).lower()}", []).append(stem)
        for hf in links.get("huggingface") or []:
            owners.setdefault(f"huggingface:{hf.lower()}", []).append(stem)

    # A warning, not an error: one paper can release two benchmarks.
    warnings = [f"warning: {', '.join(stems)} share {link}; merge them if they are one benchmark"
                for link, stems in sorted(owners.items()) if len(stems) > 1]

    # Featured sets in data/about.yaml must name entries that exist.
    about = load_yaml((ROOT / "data" / "about.yaml").read_text()) or {}
    for c in about.get("collections") or []:
        for eid in c.get("entries") or []:
            if eid not in entries:
                errors.append(f"data/about.yaml: collection {c.get('id')!r} names {eid!r}, which is not an entry")

    # Pass-2 term files.
    terms_validator = Draft202012Validator(json.loads((ROOT / "schema" / "terms.schema.json").read_text()))
    term_files = sorted((ROOT / "terms").glob("*.yaml"))
    for path in term_files:
        try:
            t = load_yaml(path.read_text())
        except yaml.YAMLError as err:
            mark = getattr(err, "problem_mark", None)
            where = f" at line {mark.line + 1}" if mark else ""
            errors.append(f"terms/{path.stem}: invalid YAML{where}; quote strings that contain ': ' or ' #'")
            continue
        for err in terms_validator.iter_errors(t):
            loc = "/".join(str(p) for p in err.absolute_path) or "(root)"
            errors.append(f"terms/{path.stem}: {loc}: {err.message}")
        if isinstance(t, dict) and t.get("entry") != path.stem:
            errors.append(f"terms/{path.stem}: entry {t.get('entry')!r} does not match the file name")
        if path.stem not in entries:
            errors.append(f"terms/{path.stem}: no entry with this id")

    for line in errors + warnings:
        print(line)
    print(f"{len(entries)} entries, {len(term_files)} term files, {len(errors)} problems", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
