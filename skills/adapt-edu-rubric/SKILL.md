---
name: adapt-edu-rubric
description: >-
  Use when a team wants to "adapt the MRBench dimensions for our tutor",
  "localize a tutoring or feedback rubric", "make a marking guide for our
  AI grader in Tanzania", or has found a rubric in the awesome-edu-ai-evals
  catalog that was written for an English-speaking, high-income classroom.
  Rewrites the criteria so they judge what matters where the tool is used:
  the national curriculum and its methods, the language of instruction and
  learners' home languages, reading level, class size, devices and
  materials actually available, exam marking schemes, and culture, and
  records every change and why. Produces an adapted rubric with anchors, a
  change log, and a plan to check it with local teachers. Not for choosing
  benchmarks (find-edu-benchmarks) or for applying a finished rubric to
  transcripts or feedback (score-edu-transcripts).
license: CC-BY-4.0
metadata:
  title: Adapt an education-AI evaluation rubric to a local setting
  version: "0.1.0"
  status: draft
  authors: "Zezhen Wu"
  org: TAF
  tags: "education-ai, evaluation, rubrics, localization, lmic"
  consumes: "source-rubric, setting-profile"
  produces: "adapted-rubric"
---

## What it does

Takes an open rubric or evaluation framework for tutoring, feedback, grading, or lesson and item generation (for example MRBench's eight pedagogical dimensions, the LearnLM pedagogy rubric, or the holistic scoring rubric of an essay set such as ASAP 2.0) and adapts it to one setting, so that a response that would help a learner or teacher there scores well, and one that would work only in a well-resourced, English-speaking classroom does not.

Rubrics written in high-income settings often reward a tutor for long Socratic exchanges a learner on a shared, pay-per-megabyte phone will never finish, suggest "look it up online" or "ask a parent to check your homework", use another country's grade names, methods, and examples, and treat a learner's home language or code-switching as an error. Lesson-plan rubrics assume small classes, a projector, and printed worksheets. Essay rubrics can penalize second-language English that does not block meaning. This skill rewrites those criteria, adds what the setting needs, and keeps a log so the adaptation can be reviewed and cited.

## When to use it

### Use it when
- A team has chosen a rubric from the catalog and serves learners or teachers outside the setting it was written for
- A rubric must be translated and the team wants more than a word-for-word translation
- Local teachers say the rubric "rewards the wrong answers here", or it rewards a method the national curriculum does not teach

### Do not use it when
- The team hasn't chosen a starting rubric; run `find-edu-benchmarks` first
- The rubric is fine and the team needs to score transcripts or feedback; use `score-edu-transcripts`
- The source is a multiple-choice test with an answer key rather than a rubric; there is nothing to adapt with this skill
- The license forbids derivatives; say so and stop (check the entry's license)

## Before you start

1. **Required.** The source rubric: its criteria, definitions, and scale (from the paper or repository, or the entry's terms file in the awesome-edu-ai-evals repository, `terms/<id>.yaml`), and its license.
2. **Required.** The setting: country, the tool's role (tutoring, feedback, grading, lesson or item generation, teacher support), users, grades and subject, the language of instruction and the languages learners and teachers actually use, and reading level.
3. **Required.** The curriculum, syllabus, or standards the tool should follow (for example Kenya CBC, NCERT textbooks, a national exam board's marking scheme) and the classroom conditions: class size, devices and connectivity, textbooks and materials available.
4. **Helpful.** Two or three real transcripts or samples of AI feedback or generated materials, and access to local teachers (and a curriculum specialist) for review.

## What it draws on

- The catalog's construct taxonomy (`../find-edu-benchmarks/references/constructs.md`), especially constructs about scaffolding and not revealing answers, mistake diagnosis, curriculum alignment, language and reading-level fit, cultural relevance, feasibility in the classroom, and fairness across learner groups.
- The country's curriculum framework, syllabus, and teacher guides, its national exam marking schemes, and its language-of-instruction policy.

## How to do it

1. **Map each criterion.** List every criterion in the source rubric with its definition and the construct it measures. Note the constructs the taxonomy marks as contested: these are where high-income rubrics most often reward the wrong answer for a low-resource setting (for example how much a tutor should withhold the answer, or what counts as good feedback tone).
2. **Mark each one keep, rewrite, or drop.** Rewrite criteria that assume resources the setting lacks (one-to-one devices, steady data, internet search, printers and projectors, small classes, literate parents in the language of instruction), that follow another country's curriculum, methods, or grade names, or that judge tone, praise, or examples by another culture's norms. Drop criteria that cannot be judged in this setting. Keep the rest unchanged.
3. **Add what is missing.** Add criteria for constructs the setting needs and the source lacks. Common ones: follows the national curriculum and the methods and terms learners' teachers use; uses the learner's language, accepting code-switching, at a reading level the grade can follow; uses local names, money, and contexts; fits the device and channel (short turns on WhatsApp or SMS, works on a feature phone); for teacher tools, plans that work with large mixed-ability classes and the materials at hand; for grading, marks that follow the national marking scheme and do not penalize second-language features that leave meaning clear.
4. **Write anchors.** For each criterion, write what a 1 (or "fail") and a top score look like, with an example drawn from the setting.
5. **Keep a change log.** One line per change: source criterion, what changed, why, and the curriculum document or local fact behind it.
6. **Plan a check.** Have two local teachers who teach that grade and subject score the same 20 to 30 responses with the adapted rubric; compute agreement and revise criteria they disagree on before using it at scale.

## Output template

```
## Adapted rubric: <name> for <setting>
Source: <rubric, version, license>

| # | Criterion | Definition | Anchors (fail / pass) | Construct | Status |
|---|---|---|---|---|---|
| 1 | ... | ... | ... | ... | kept / rewritten / new |

## Change log
- <criterion>: <change> because <reason> (<curriculum document or fact>)

## Review plan
<who reviews, how many responses, agreement threshold>
```

## What to check before relying on this

- Every rewritten criterion cites a curriculum document, marking scheme, or stated local fact, not a guess.
- Local teachers, not the model, have the last word on what good teaching and fair marking look like there.
- If the source license requires attribution or share-alike (MRBench is CC BY-SA 4.0), the adapted rubric carries it. If the entry has no license (the LearnLM rubric is published in a paper with no data release), say the team must check reuse terms.

## Where it goes wrong

- Translating the words but keeping the assumptions (a Hindi rubric that still rewards "search for a video explanation" or US-style word problems in dollars).
- Lowering the bar: adapting to scarce resources must never mean accepting wrong maths, unfair grades, or content unsafe for children.
- Treating the home language or code-switching as an error when it is how learners understand best.
- Adding so many criteria that raters can't apply them consistently.
