"""Rank catalog entries for a setting (standard library only).

Example:
    python filter_catalog.py --sections tutoring --countries Kenya --regions AFR \
        --income lower-middle --languages Swahili English --subjects math \
        --levels primary lower_secondary --users learner --curricula CBC KCPE --top 25
    python filter_catalog.py --ids mrbench m3exam      # print the full rows for these entries

Scores (higher is better): main focus (--sections) match 4, item country match 4, same WHO region 2, same income group 1,
curriculum match 2 (a word you pass appears in the entry's curricula), language match 3
(1 if English is the only match, since most entries are English), subject overlap 2 (1 when the
entry is any_subject or multi_subject), education level overlap 1, intended user overlap 1,
judged scoring (rubric judge, educator or annotator rating, trained scorer, simulated learner,
human role-play, real users) 1, human-rated responses 2 when --rated is set, paper or released
dataset rather than grey literature 1, open data 1, native LMIC items 1.
Entries matching nothing on main focus, place, curriculum, language, subject, level, or user are
left out. A filter value that matches no entry at all is reported on stderr (check its spelling
against the CSV: country names in English, languages by name, coded values in snake_case).
"""

import argparse
import csv
import sys
from pathlib import Path

CATALOG = Path(__file__).resolve().parent.parent / "references" / "catalog.csv"
JUDGED = {"rubric_llm_judge", "educator_rating", "annotator_rating", "trained_scorer",
          "simulated_learner", "human_role_play", "real_user_data"}
BROAD_SUBJECTS = {"any_subject", "multi_subject"}
LISTS = ["sections", "countries", "regions", "income", "languages", "subjects", "levels", "users", "curricula"]
COLUMN = {"sections": "readme_section", "countries": "item_countries", "regions": "who_regions",
          "income": "income_groups", "languages": "item_languages", "subjects": "subjects",
          "levels": "education_levels", "users": "intended_users"}


def split(v: str) -> set[str]:
    return {x.strip().lower() for x in (v or "").split(";") if x.strip()}


def truthy(v: str) -> bool:
    return (v or "").strip().lower() in {"true", "yes", "1"}


def main() -> None:
    p = argparse.ArgumentParser()
    for name in LISTS:
        p.add_argument(f"--{name}", nargs="*", default=[])
    p.add_argument("--rated", action="store_true", help="favour entries that release human-rated responses")
    p.add_argument("--top", type=int, default=25)
    p.add_argument("--ids", nargs="*", default=[], help="print every field of these entries and stop")
    a = p.parse_args()
    want = {k: {x.lower() for x in getattr(a, k)} for k in LISTS}

    if not CATALOG.exists():
        sys.exit(f"{CATALOG} is missing; build it from the repository with `uv run scripts/build_skills_data.py`.")
    catalog = list(csv.DictReader(CATALOG.open()))

    if a.ids:
        by_id = {r["id"]: r for r in catalog}
        for i in a.ids:
            r = by_id.get(i)
            print(f"## {i}" + ("" if r else "  (not in the catalog)"))
            for k, v in (r or {}).items():
                if v:
                    print(f"{k}: {v}")
            print()
        return

    for k, col in COLUMN.items():
        seen = set().union(*(split(r.get(col, "")) for r in catalog))
        unknown = sorted(want[k] - seen)
        if unknown:
            print(f"note: --{k} {' '.join(unknown)} matches no entry", file=sys.stderr)
    every_curriculum = " ".join((r.get("curricula") or "").lower() for r in catalog)
    for c in sorted(c for c in want["curricula"] if c not in every_curriculum):
        print(f"note: --curricula {c} matches no entry", file=sys.stderr)

    rows = []
    for r in catalog:
        subjects = split(r.get("subjects", ""))
        curricula = (r.get("curricula") or "").lower()
        hits = {
            "focus": want["sections"] & split(r.get("readme_section", "")),
            "country": want["countries"] & split(r["item_countries"]),
            "region": want["regions"] & split(r["who_regions"]),
            "income": want["income"] & split(r["income_groups"]),
            "curriculum": {c for c in want["curricula"] if c in curricula},
            "language": want["languages"] & split(r["item_languages"]),
            "subject": want["subjects"] & subjects,
            "level": want["levels"] & split(r.get("education_levels", "")),
            "user": want["users"] & split(r["intended_users"]),
        }
        broad = bool(want["subjects"]) and not hits["subject"] and bool(subjects & BROAD_SUBJECTS)
        if not (hits["focus"] or hits["country"] or hits["region"] or hits["curriculum"] or hits["language"]
                or hits["subject"] or broad or hits["level"] or hits["user"]):
            continue
        rated = truthy(r.get("rated_responses", ""))
        score = (4 * bool(hits["focus"]) + 4 * bool(hits["country"]) + 2 * bool(hits["region"]) + bool(hits["income"])
                 + 2 * bool(hits["curriculum"])
                 + (3 if hits["language"] - {"english"} else bool(hits["language"]))
                 + (2 if hits["subject"] else int(broad)) + bool(hits["level"]) + bool(hits["user"])
                 + bool(JUDGED & split(r["eval_methods"])) + (2 if a.rated and rated else 0)
                 + (r.get("venue", "") != "grey_literature") + (r["open_data"] == "open")
                 + (r["item_origin"] == "native LMIC"))
        why = [k for k, v in hits.items() if v] + (["subject (broad)"] if broad else [])
        rows.append((score, r, why, rated))
    rows.sort(key=lambda x: -x[0])
    for score, r, why, rated in rows[:a.top]:
        print(f"{score:2d}  {r['id']}  |  {r['name']} ({r['year']})  |  {r.get('readme_section', '')}  |  "
              f"matches: {', '.join(why)}  |  {r['item_languages']}  |  {r['item_countries']}  |  "
              f"{r['item_origin']}  |  curricula: {r.get('curricula') or 'none stated'}  |  "
              f"{r.get('education_levels', '')}  |  {r['eval_methods']}  |  rated responses: {'yes' if rated else 'no'}  |  "
              f"{r['open_data']}{'  |  grey literature' if r.get('venue') == 'grey_literature' else ''}  |  "
              f"constructs: {r['constructs'] or 'none recorded'}  |  confidence {r['confidence']}")
    print(f"\n{len(rows)} entries matched at least one criterion; showing {min(a.top, len(rows))}.")


if __name__ == "__main__":
    main()
