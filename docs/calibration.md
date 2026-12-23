# Calibration labelling instructions

The screening models are chosen and checked against labels that Claude agents give a sample of
records (`scripts/calibration.py`). Your labels are the reference the models are measured against,
so take more care than a screener can: read the record, and when the abstract alone can't settle the
label, take a quick look at the source.

Each agent gets one batch file, `search/work/calibration/<set>-bNN.jsonl`, with one record per line:
its id, links and the exact text the screener sees (`text`).

## The labels

Use the screening definitions in `scripts/screen.py` (`SCOPE`, then the labels in `SYSTEM_STRICT`),
and the scope and edge cases in `docs/plan.md`. In short:

- `benchmark`: new test items plus a way to score model outputs, for an in-scope task, released or
  presented for reuse (named, public, available on request, or itself a dataset, repository or
  published evaluation set). Datasets of student work with human scores count. Exam and curriculum
  question sets count only when the items come from real K-12, national school-leaving,
  curriculum or textbook, or teacher-certification sources.
- `eval_framework`: a framework, rubric, taxonomy or set of criteria for judging AI models'
  educational outputs, meant for others to apply.
- `borderline`: a substantial new test set or rubric whose release status you still can't tell
  after a quick look.
- `survey`: a review of benchmarks, datasets or evaluation methods for language models in education.
- `related_guidance`: policy, ethics or procurement guidance that doesn't define how to judge outputs.
- `exclude`: everything else. Give the reason in `gold_reason`, starting with one of the screening
  exclude reasons (`study_no_release`, `user_or_impact_study`, `model_or_method`, `training_data`,
  `out_of_scope_task`, `not_education`, `not_generative_ai`, `other`).

The label is what the record truly is, not what its abstract happens to say. If a quick look shows
that a study did release its items, label it `benchmark`.

## How

1. For each record, read `text`. If it settles the label, give it.
2. Otherwise take at most two tool calls to check the source: the arXiv abstract page or paper
   (`$PC scan /papers/<id>/content.lines "github" "huggingface" "available" "release"` to find a
   release statement, or `$PC cat /papers/<id>/content.lines --lines 1-300`, where `<id>` is the
   `paperclip_id` or `arx_<arXiv ID>`; `$PC` is defined in `docs/extraction.md`; or WebFetch;
   never `$PC search`, which is capped at 30 a day for the whole project), the Hugging Face card
   (`curl -s https://huggingface.co/datasets/<id>/raw/main/README.md | head -80`), the GitHub README
   (`gh api repos/<owner>/<repo>/readme -H "Accept: application/vnd.github.raw" | head -80`), or the
   page at `url`. Set `checked_source: true`.
3. Append one line per record to `search/calibration/<set>-bNN.jsonl` (named after your batch):

   ```json
   {"id": "r_0a1b2c3d4e", "gold_label": "benchmark", "gold_reason": "Releases 2,000 Swahili tutoring dialogues on Hugging Face for evaluating tutors.", "checked_source": true}
   ```

Label every record in the batch. Don't read the screening results (`search/screening.csv`,
`search/work/screen_results.jsonl`): the labels must be independent of the models they measure.
Edit only your label file. Never read or print `.env`, and don't run git. Report the counts per
label and any record where the rules didn't give a clear answer.
