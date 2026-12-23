# Screening decisions

Each prompt and model choice in `scripts/screen.py`, and the calibration numbers behind it. Recall
is the share of hand-labelled entries (benchmark, framework or borderline in
`search/calibration.csv`) that the model keeps. The labelling protocol is in `docs/calibration.md`.

## First pass (title_abstract): gpt-6-luna, prompt edu-v2

Set A: 230 records drawn before any screening, stratified by track and query type (random,
LMIC and multilingual, anchor citers, task queries, datasets and repositories, grey literature,
survey references). Of these, 33 were labelled entries.

| Prompt | Recall | Precision | Keep/drop agreement |
|---|---|---|---|
| edu-v1 | 93.9% (31/33) | | |
| edu-v2 | 100% (33/33) | 53.2% | 87.4% |

edu-v1 missed an African-language tutoring dataset (read as training data) and the Eedi
misconception competition (read as not generative AI). edu-v2 added misconception diagnosis to
the scope and made non-English and LMIC datasets with a test split borderline, not training data.

Full run, December 2026: 37,133 records for $1.82 (31,768 first, then 5,564 found in the
reference lists of surveys the full pass identified). It kept 3,572 (benchmark, framework or
borderline). Every anchor entry's records were kept.

## Strict pass: gpt-6.1-sol, prompt edu-strict-v2

Set B: 200 records drawn from the first pass's keeps, 82 labelled entries. Strict results on set
A's first-pass keeps (62 records, 33 entries) are reported separately: edu-strict-v2 was revised
by reading set B's misses only, so set A is its held-out check.

| Model, prompt | Set B recall | Set B precision | Set A recall |
|---|---|---|---|
| gpt-6.1-terra, edu-strict-v1 | 73.2% (60/82) | 77.9% | |
| gpt-6.1-sol, edu-strict-v1 | 79.3% (65/82) | 74.7% | 87.9% (29/33) |
| gpt-6.1-sol, edu-strict-v2 | 96.3% (79/82) | 59.8% | 100% (33/33) |

On edu-strict-v1 sol and terra agreed on keep or drop for 87.8% of 262 records, below the 95%
needed to use the cheaper model, and terra's recall was lower; sol it is. edu-strict-v1 dropped
one entry in five, mostly studies whose abstracts don't mention a release that the paper or
repository makes, non-English tutoring data introduced as training data, and evaluation protocols
(an educator arena) not read as frameworks. edu-strict-v2 sends a record on as borderline when it
builds a test set or rubric that is more than a handful of ad hoc items and only the full text can
tell whether it is released. It trades precision for recall: about two thirds of the first pass's
keeps go on to extraction, where a reader with the full text decides. A wrongly kept record costs
one quick look in extraction; a wrongly dropped one is lost.

## Spot-check of exclusions

Set C: half from what the strict pass dropped, half from first-pass exclusions with the reasons
where entries hide (`RISKY_REASONS` in `scripts/calibration.py`). Results go here once labelled.
