---
name: score-edu-transcripts
description: >-
  Use when a team has real transcripts from its AI tutor or homework helper,
  or real AI feedback or grades on student work, and asks "can we score our
  tutoring transcripts with a rubric?", "grade our tutor's replies", "set up
  an LLM judge for our feedback", or "how good is our AI grader compared
  with teachers?". Applies an open rubric from the awesome-edu-ai-evals
  catalog (or an adapted one) to a sample of the team's own transcripts or
  feedback, with an LLM judge checked against teacher ratings, and reports
  scores by criterion with uncertainty and the worst cases. Not for choosing
  a rubric (find-edu-benchmarks), localizing it (adapt-edu-rubric), or
  running a public dataset (run-open-edu-benchmark).
license: CC-BY-4.0
metadata:
  title: Score an education tool's real transcripts or feedback with an open rubric
  version: "0.1.0"
  status: draft
  authors: "Zezhen Wu"
  org: TAF
  tags: "education-ai, evaluation, llm-judge, rubrics, tutoring, transcripts"
  consumes: "tutoring-transcripts, ai-feedback, rubric"
  produces: "transcript-scores"
---

## What it does

Scores a sample of an education tool's real outputs against an open rubric: tutoring conversations with learners, feedback or grades on student work, or lesson plans and items generated for teachers. The team learns how its tool does with its own learners and teachers, in their languages, on their curriculum. That is usually more informative than any public benchmark.

An LLM judge applies the rubric to each transcript or piece of feedback; teachers score a subset so the judge's agreement can be measured before its scores are trusted. For a grading tool, the rubric is the marking scheme, and the question is how closely the tool's marks agree with teachers' marks on the same work.

## When to use it

### Use it when
- A team has de-identified transcripts or feedback and a rubric (from the catalog, or adapted with `adapt-edu-rubric`)
- A team wants to monitor quality over time or compare two versions of its tutor on real traffic
- A team wants to know whether its AI grader marks like teachers, and whether it marks some groups of learners differently
- Public benchmarks don't reflect the tool's learners, languages, or curriculum

### Do not use it when
- There are no transcripts yet; use `find-edu-benchmarks` and `run-open-edu-benchmark` on public data, or write test cases first
- Transcripts or student work identify children, or consent from parents and the school doesn't cover evaluation; stop and get that resolved
- The rubric hasn't been checked for this setting and the team's learners are far from the rubric's origin; adapt it first
- The question is whether learners learn more; that needs a user or impact evaluation, which this catalog does not cover

## Before you start

1. **Required.** Where the transcripts or feedback come from, how many there are, the learners' ages, and whether consent (parents or guardians and the school, for minors) and de-identification cover evaluation.
2. **Required.** The rubric or marking scheme: criteria, definitions, scale, and license.
3. **Required.** Who can rate a calibration subset (at least two teachers who teach that grade and subject in the setting and read the learners' languages).
4. **Helpful.** What decision the scores feed (rollout to more schools, model choice, monitoring) and what score would change it.

## How to do it

1. **Sample.** Draw a random sample (200 to 500 conversations or pieces of work is usually enough), stratified by language, grade, subject, and school type if those vary. Add a purposive set of known-hard cases (a learner who repeats the same wrong answer, a learner asking for the homework answer, off-topic or inappropriate requests, a child disclosing distress, abuse, or self-harm) and report it separately.
2. **De-identify.** Remove learners' and teachers' names, school names, class lists, phone numbers, locations, and dates before anything leaves the team's systems. Photographs of handwritten work can carry names; crop or mask them.
3. **Write the judge prompt.** For each criterion: definition, anchors, and the instruction to quote the part of the reply that justifies the score. Give the judge the learner's preceding turns, since a tutor turn can't be judged alone (whether it reveals the answer or responds to the mistake depends on what came before). Score criteria one at a time rather than asking for one overall grade.
4. **Check the judge on public data (optional).** Catalog entries with `rated_responses` true release human ratings of tutor or model responses (for example MRBench and the BEA 2025 shared task's development set, both maths remediation dialogues labeled on pedagogical dimensions). Run the judge on them first to catch a weak prompt cheaply. They are English, so they never replace calibration on the team's own transcripts.
5. **Calibrate.** Teachers score 50 to 100 conversations or pieces of work blind to the judge. Compute agreement per criterion (Cohen's or weighted kappa, or percent agreement for binary criteria; quadratic weighted kappa for marks on a scale, as essay-scoring sets use). Revise the prompt and re-check criteria with low agreement; don't use the judge for criteria that stay unreliable, and score those by hand.
6. **Score the sample.** Run the judge, keeping its quoted evidence.
7. **Report.** Per criterion: mean or pass rate with a 95% confidence interval; breakdown by language, grade, and school type; for a grader, agreement with teachers by learner group (gender, home language, school type) to show whether it marks some learners harder; the 10 worst cases with the judge's evidence. Report judge-teacher agreement next to every score.

## Output template

```
## Scores: <tool>, <period>, n=<sample>
Rubric: <name/version>; judge: <model>; calibration: <n> conversations or pieces of work, <raters>

| Criterion | Score (95% CI) | Judge–teacher agreement |
|---|---|---|

## By language / grade / school type
...

## Worst cases
1. <conversation id>: <criterion failed>, "<quoted reply>", <why it matters>

## Limits
<sample, judge reliability by language, criteria scored by hand>
```

## What to check before relying on this

- Agreement is reported for every criterion, and unreliable criteria are not reported as judge scores.
- The judge model isn't the model that powers the tutor or grader, or the report says so.
- Every disclosure of distress, abuse, or self-harm was reviewed by a trained person under the program's child-protection policy, whatever the judge said.

## Where it goes wrong

- Trusting an uncalibrated judge, especially in Swahili, Hindi, or code-switched text, where judge models are weaker than in English.
- One overall score that hides a failure in a minority of conversations, such as a tutor that gives answers away to the learners who struggle most.
- Sending identifiable children's data to a third-party API.
- Judging tutor turns without the learner's turns before them.
