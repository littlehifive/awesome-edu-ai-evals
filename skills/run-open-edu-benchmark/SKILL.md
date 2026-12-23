---
name: run-open-edu-benchmark
description: >-
  Use when a team wants to "run MathTutorBench on our tutor model",
  "evaluate our LLM on M3Exam's Swahili questions", "score essays from
  ASAP 2.0 with our grader", or "set up lm-evaluation-harness for an
  education benchmark". Runs an open dataset from the awesome-edu-ai-evals
  catalog through an existing harness (the benchmark's own repository,
  EleutherAI lm-evaluation-harness) or a short script, with settings
  recorded so results can be compared and reproduced. Produces scores with
  the exact commands, versions, prompts, and a note on what the benchmark
  does and doesn't show for the team's learners and teachers. Not for
  choosing a benchmark (find-edu-benchmarks) or scoring the team's own
  transcripts or feedback (score-edu-transcripts).
license: CC-BY-4.0
metadata:
  title: Run an open education benchmark through an existing harness
  version: "0.1.0"
  status: draft
  authors: "Zezhen Wu"
  org: TAF
  tags: "education-ai, evaluation, benchmarks, reproducibility"
  consumes: "benchmark-choice, model-access"
  produces: "benchmark-scores"
---

## What it does

Runs one open benchmark from the catalog against one or more models, through the harness that already supports it where one exists, and records every setting that changes the score. The benchmark can be a tutoring set (writing the next tutor turn, spotting a learner's mistake), a grading set (student essays with teacher scores), or an exam or curriculum question set.

Small choices change benchmark results a lot: the prompt template, few-shot examples, answer extraction, temperature, which split was used, how image questions are handled, and, for judged benchmarks, which judge or reward model scores the outputs. This skill fixes and records them so scores can be compared across models and over time.

## When to use it

### Use it when
- The team has chosen an open benchmark (open data in the catalog) and has API or weight access to the models
- A team needs a quick baseline before investing in its own evaluation, for example whether a model knows a country's exam content in the learners' language before building a tutor on it
- Someone reports a score and the team wants to reproduce it

### Do not use it when
- The dataset is gated or closed; apply for access or accept its terms first (some gated sets approve automatically once terms are accepted), or pick another entry
- The goal is to judge how the tool teaches or gives feedback to real learners; benchmarks rarely show that, so use `score-edu-transcripts`
- The benchmark's license forbids the intended use (check the entry; some education sets are non-commercial)

## Before you start

1. **Required.** The catalog entry (name and link) and the split or subset to run (for example one language of a multilingual exam set).
2. **Required.** The models, how they are accessed (API or local weights), whether they take images, and the budget, including judge or grader calls.
3. **Helpful.** A score from the original paper or its leaderboard to sanity-check against.

## How to do it

1. **Find the harness.** Check, in this order:
   - **The benchmark's own repository**, which often has an evaluation script and sometimes a leaderboard. MathTutorBench, for example, defines its tasks as config files, scores tutor turns with a trained pedagogical reward model, and keeps a leaderboard in its README.
   - **EleutherAI lm-evaluation-harness** for multiple-choice exam and curriculum sets: list tasks with `lm_eval --tasks list | grep -i <name>`. If there is no task, write a task YAML that points at the Hugging Face dataset and load it with `--include_path`.
   - **Grading and essay-scoring sets** (student work with teacher scores) have no common harness: prompt the model with the rubric and the essay, parse the score deterministically, and compute quadratic weighted kappa against the human score (for example `sklearn.metrics.cohen_kappa_score(y_true, y_pred, weights="quadratic")`), per prompt as well as overall.
   - **Tutoring sets with human labels on tutor responses** can also test an LLM judge rather than a tutor: score the released responses with the judge and report agreement or correlation with the human labels. Use the released split; some shared tasks keep the test labels hidden.
   - If none fits, write a short script: load the dataset from Hugging Face or the repository, format each item with a fixed prompt, parse the answer deterministically, and score with the benchmark's stated metric.
2. **Fix the settings.** Record: harness name and version (or commit), dataset version or commit, split or subset, prompt template, few-shot count and which examples, temperature (use 0 where possible), max tokens, answer-extraction rule, how image questions are handled, judge or reward model and version if the benchmark uses one, model names and versions, date.
3. **Smoke test.** Run 20 items; read the raw outputs and the parsed answers or scores to catch formatting failures and scripts the model mishandles (Devanagari, Ge'ez, right-to-left text).
4. **Run and score.** Run the full split. Report the metric with a 95% confidence interval (bootstrap or binomial). Small language subsets give wide intervals; say so rather than ranking models on them.
5. **Sanity-check.** Compare with the paper's or leaderboard's numbers; explain any large gap (different prompt, split, judge, image handling, or model version).
6. **Interpret.** Say what the score measures and what it doesn't for the team's use, using the catalog entry's item origin, languages, curricula, item provenance, and scoring method.

## Output template

```
## <Benchmark> results, <date>
| Model | Metric (95% CI) | n |
|---|---|---|

Settings: harness <name@version>, dataset <version/commit>, split <..>, prompt <file or text>, shots <k>, temperature <t>, extraction <rule>, images <included / excluded / text-only subset>, judge <model@version or none>

Reproduce:
<exact commands>

What this shows / doesn't show for <use>:
<2-3 sentences>
```

## What to check before relying on this

- Contamination: exam papers and competition essays are widely posted online and may be in the model's training data; newer or held-out splits are safer, and some benchmarks ask users not to post their items.
- Answer parsing failures are counted as wrong and reported, not silently dropped.
- Questions that need an image are run with the image, or excluded and reported as excluded, never answered blind and mixed in.
- The license allows the use, and gated data stays where its terms require.

## Where it goes wrong

- Comparing scores produced with different prompts, splits, or judges.
- Reporting exam or problem-solving accuracy as evidence that a tutor teaches well.
- Running a translated benchmark and calling the result a measure of performance in that country's classrooms.
