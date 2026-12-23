# Changelog

## 0.1.1 - 2026-12-23
Test-run against the finished catalog (1,328 entries): all three evals passed. Fixes from the run: the filter script ranks on main focus (`--sections`), so tutoring sets reach the top for a tutor (MRBench went from 44th to 15th and MathDial from 121st to 13th in eval 1); `--ids` prints full rows; filter values that match no entry are reported, since they are often gaps; the output template no longer claims a construct is "not covered by anything in the catalog" from the shortlist alone. Still not reviewed by a person.

## 0.1.0 - 2026-12-23
First draft, ported from find-health-benchmarks in awesome-health-ai-evals and rewritten for education (tutoring, feedback, grading, lesson and item generation) with the edu catalog's facets; filter script ranks on curriculum, subject, education level and rated responses; three evals; not yet reviewed by a person or test-run against the finished catalog.
