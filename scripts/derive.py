"""Labels derived from entry facts: income group, WHO region, grounding, research vs practice,
where an evaluation is published (source_type) and which search track found it (found_via).

Used by the site, README, counts and skills builds.
"""

from __future__ import annotations

import csv
from functools import lru_cache

from common import ROOT

INCOME_ORDER = ["low", "lower-middle", "upper-middle", "high"]


@lru_cache
def countries() -> dict[str, dict]:
    with (ROOT / "data" / "countries.csv").open() as f:
        return {row["iso3"]: row for row in csv.DictReader(f)}


# display names where cutting the World Bank name at the comma would be ambiguous or odd
DISPLAY = {"COD": "DR Congo", "COG": "Republic of the Congo", "KOR": "South Korea", "PRK": "North Korea",
           "HKG": "Hong Kong", "MAC": "Macao"}


def country_name(code: str) -> str:
    if code == "GLOBAL":
        return "Global"
    if code == "UNKNOWN":
        return "Unknown"
    if code in DISPLAY:
        return DISPLAY[code]
    name = countries().get(code, {}).get("name", code)
    return name.split(",")[0]


def income_groups(codes: list[str]) -> list[str]:
    """Distinct World Bank income groups of the given countries, poorest first."""
    groups = {countries()[c]["income_group"] for c in codes if c in countries()}
    return [g for g in INCOME_ORDER if g in groups]


def who_regions(codes: list[str]) -> list[str]:
    return sorted({countries()[c]["who_region"] for c in codes
                   if c in countries() and countries()[c]["who_region"]})


def item_countries(entry: dict) -> list[str]:
    geo = entry["geography"]
    codes = list(geo.get("item_origin_countries", []))
    for s in geo.get("subsets", []):
        codes += [c for c in s.get("countries", []) if c not in codes]
    return codes


def grounding(entry: dict) -> str:
    """native LMIC / adapted / translated only / high-income only / global or unknown."""
    geo = entry["geography"]
    groups = income_groups(item_countries(entry))
    lmic = any(g != "high" for g in groups)
    loc = {geo.get("localization")} | {s.get("localization") for s in geo.get("subsets", [])}
    if lmic and "native" in loc:
        return "native LMIC"
    if lmic and loc & {"adapted", "mixed"}:
        return "adapted"
    if lmic and "translated" in loc:
        return "translated only"
    if groups == ["high"]:
        return "high-income only"
    return "global or unknown"


def research_or_practice(entry: dict) -> str:
    builders = set(entry["origin"]["builder_types"])
    provenance = set(entry["origin"]["item_provenance"])
    practice = bool(builders & {"implementer", "government"}) or "real_user_queries" in provenance
    research = bool(builders & {"academic", "industry_lab"}) or entry["origin"]["venue"] != "grey_literature"
    if practice and research:
        return "both"
    return "practice" if practice else "research"


def url_of(entry: dict) -> str | None:
    """The best single link for an entry: paper, then arXiv, DOI, dataset, code, report, website."""
    links = entry.get("links", {})
    return (links.get("paper") or (f"https://arxiv.org/abs/{links['arxiv']}" if links.get("arxiv") else None)
            or (f"https://doi.org/{links['doi']}" if links.get("doi") else None)
            or links.get("dataset")
            or (f"https://huggingface.co/datasets/{links['huggingface'][0]}" if links.get("huggingface") else None)
            or links.get("code") or links.get("report") or links.get("website"))


SOURCE_TYPES = ["paper", "dataset card", "repository", "report or web page"]


def source_type(entry: dict) -> str:
    """Where the evaluation is published, by its strongest link: a paper (journal, proceedings or
    preprint), else a dataset card, else a code repository, else a report, blog post or web page."""
    links = entry.get("links", {})
    if entry["origin"]["venue"] != "grey_literature" and (links.get("paper") or links.get("doi")
                                                         or links.get("arxiv") or links.get("pmcid")):
        return "paper"
    if links.get("huggingface") or links.get("dataset"):
        return "dataset card"
    if links.get("code"):
        return "repository"
    return "report or web page"


TRACK_LABELS = {"openalex": "OpenAlex", "arxiv": "arXiv", "paperclip": "paperclip", "survey_refs": "survey references",
                "hf_github": "Hugging Face or GitHub", "grey": "grey literature", "hand": "added by hand"}
TRACK_ORDER = ["openalex", "arxiv", "paperclip", "survey_refs", "hf_github", "grey"]


@lru_cache
def record_tracks() -> dict[str, list[str]]:
    """Search tracks of every record, from the committed search/records.csv."""
    path = ROOT / "search" / "records.csv"
    if not path.exists():
        return {}
    with path.open() as f:
        return {r["id"]: [t for t in r["tracks"].split(";") if t] for r in csv.DictReader(f)}


def found_via(entry: dict) -> list[str]:
    """Every search track that found one of the entry's records, in TRACK_ORDER; ["hand"] for an
    entry added by hand."""
    tracks = {t for rid in entry["provenance"]["records"] for t in record_tracks().get(rid, [])}
    return [t for t in TRACK_ORDER if t in tracks] or ["hand"]
