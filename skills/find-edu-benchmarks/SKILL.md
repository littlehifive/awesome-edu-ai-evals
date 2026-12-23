---
name: find-edu-benchmarks
description: >-
  Use when a team building or buying an AI tutor, feedback or grading tool,
  lesson or item generator, or teacher assistant asks "which benchmarks
  should we use?", "how do we evaluate our tutor bot?", "is there an eval
  set for maths tutoring in Swahili?", or "what do other groups measure?".
  Matches the tool's role, users, grades, subjects, country, languages, and
  curriculum to entries in the awesome-edu-ai-evals catalog and to the
  constructs those entries judge, and says plainly where no grounded
  benchmark exists. Produces a short list of benchmarks and frameworks with
  why each fits, what it misses for this setting, and the constructs left
  uncovered. Not for writing a new rubric (adapt-edu-rubric), scoring the
  team's own transcripts or feedback (score-edu-transcripts), or running a
  dataset (run-open-edu-benchmark).
license: CC-BY-4.0
metadata:
  title: Find education benchmarks that fit an AI tool and its setting
  version: "0.1.0"
  status: draft
  authors: "Zezhen Wu"
  org: TAF
  tags: "education-ai, evaluation, benchmarks, tutoring, lmic"
  consumes: "tool-description"
  produces: "benchmark-shortlist"
---

## What it does

Finds the benchmarks and evaluation frameworks in the awesome-edu-ai-evals catalog that fit one education tool, and shows what they would and would not tell the team.

Most education benchmarks are in English and come from high-income settings, and many test whether a model can solve a problem rather than whether it can teach it. A team running a WhatsApp maths tutor for grade 5 learners in Kenyan public schools, or a lesson-planning assistant for a teacher with 70 mixed-ability learners, one textbook for every three children, and a home language that differs from the language of instruction, usually finds that nothing fits exactly. This skill says that clearly, picks the closest entries, and names the gaps, so the team knows what it still has to build or adapt.

## When to use it

### Use it when
- A team asks which benchmarks or eval sets to use for an AI tutor, homework helper, feedback or grading tool, lesson or item generator, or teacher assistant
- Someone wants to know whether an eval exists for a specific language, country, curriculum, grade, subject, or user group
- A funder or ministry asks "how was this tutor evaluated, and against what?"
- A team is about to report GSM8K, MATH, or MMLU scores as evidence that a tutor teaches well

### Do not use it when
- The team already knows which benchmark it wants and needs to run it; use `run-open-edu-benchmark`
- The team needs a rubric for its own setting; use `adapt-edu-rubric`
- The team has tutoring transcripts or AI feedback on student work and wants them scored; use `score-edu-transcripts`
- The question is whether the tool improves learning (pilots, RCTs, learning gains, usage studies): the catalog covers model evaluation only (Level 1), not product, user, or impact evaluation
- The question is about knowledge tracing, dropout prediction, learning-analytics dashboards, AI-text or plagiarism detection, or proctoring: those are out of the catalog's scope

## Before you start

Ask for anything the user hasn't said. Don't ask for what they have.

1. **Required.** What the tool does (tutors or explains, gives feedback on or grades student work, generates lessons, materials or assessment items, answers questions, helps teachers plan) and who uses it (learners, teachers, parents or caregivers, school leaders), with the learners' grades or ages.
2. **Required.** Country or countries, the language of instruction, and the languages learners and teachers actually write or speak in (home languages, code-switching such as Sheng or Hinglish), and the curriculum or exams the tool should follow (for example Kenya CBC, CBSE, a national school-leaving exam).
3. **Required.** Subjects, and the worst thing the tool could get wrong (giving away answers, teaching a wrong method, unfair or inconsistent grades, content outside the curriculum, content unsafe for children).
4. **Helpful.** Text, voice, or images (photographed worksheets); devices and connectivity (shared family phone, SMS, WhatsApp, one classroom device); whether the team can share transcripts or student work; whether it needs open data or can apply for gated sets.

## What it draws on

- `references/catalog.csv`: every catalog entry with its main focus (`readme_section`), item languages, item-origin countries, World Bank income group, WHO region, item-origin label (native LMIC, adapted, translated only, high-income only, global or unknown), curricula, subjects, education levels, intended users, item provenance, scoring methods, whether it releases human ratings of tutor or model responses (`rated_responses`), venue, open-data status, license, link, entry URL, the constructs it judges, and extraction confidence. Regenerate it from the repository with `uv run scripts/build_skills_data.py`.
- `scripts/filter_catalog.py`: ranks the catalog for a setting.
- `references/constructs.md`: the construct taxonomy (what evaluations judge) with definitions, built from the terms entries use.
- The live catalog at the project site, if available, for detail pages.

## How to do it

1. **Write the profile.** One line each: the tool's role, users and grades (as ISCED levels), country and income group, language of instruction and home languages, curriculum or exams, subjects, modality and devices, the top three risks. Map grades with the country's own system, not US grades (Kenya's junior school, grades 7 to 9, is lower_secondary; India's classes 6 to 8 are lower_secondary). "K-12" means primary, lower_secondary, and upper_secondary.
2. **Filter the catalog.** `references/catalog.csv` is too long to read whole. Rank it with `python scripts/filter_catalog.py` (in this skill's folder; standard library only), passing the profile, for example `--sections tutoring --countries Kenya --regions AFR --income lower-middle --languages Swahili English --subjects math --levels primary lower_secondary --users learner --curricula CBC KCPE`. Pass `--sections` with the main focus that matches the tool's role (a tutor: `tutoring`; a grading or feedback tool: `assessment_feedback`; a lesson or item generator: `teaching_materials`), and add `frameworks` when rubrics without released data would help. Add `--rated` when the team wants human-rated responses to check its own LLM judge. It scores main focus, place, curriculum, language, subject, level, user, scoring method, rated responses, venue, and open data, and prints the top rows. A note on stderr says when a value you passed matches no entry: check its spelling against the values below, and if it is spelled right, that is a gap to report (for example no entry is tagged with the curriculum). Read the top 20 to 30. Run it again with a different `--sections` to find the closest entries of another kind, and print every field of particular entries with `--ids <id> <id>`. List-valued columns are separated by `; `. Blank `income_groups` and `who_regions` mean the entry's items have no country (global) or an unknown one. Values:
   - `readme_section` (main focus): frameworks, voice, safety, tutoring, assessment_feedback, teaching_materials, multilingual_regional, knowledge_exam, learner_qa. Role comes before language, so a tutoring set in Hindi is filed under tutoring; the language and country columns still find it.
   - `subjects`: math, science, reading_literacy, writing, language_learning, social_studies, computer_science, socioemotional, pedagogy, multi_subject, any_subject (frameworks not tied to a subject), other_subject
   - `education_levels`: early_childhood, primary, lower_secondary, upper_secondary, higher_education, adult_vocational, unspecified
   - `intended_users`: learner, teacher (including tutors and teacher trainees), parent_caregiver, school_leader, unspecified
   - `eval_methods`: mcq_exact_match, automatic_metric (including agreement with human scores such as QWK), trained_scorer, rubric_llm_judge, educator_rating, annotator_rating, simulated_learner, human_role_play, real_user_data
   - `item_provenance`: real_user_queries, educator_written, learner_written, exam_questions, curriculum_textbook, student_work, human_teaching_transcripts, role_play, llm_generated, adapted_dataset, web_forum, not_applicable, unknown
   - `item_origin`: native LMIC, adapted, translated only, high-income only, global or unknown
   - `open_data`: open, gated, closed, described_only, unknown
   - `venue`: peer_reviewed, preprint, grey_literature

   Then judge the ranking yourself, best first:
   - item origin in the same country, then the same WHO region, then the same income group (native LMIC beats adapted beats translated only);
   - the same curriculum or national exam;
   - item languages that match what learners actually use, not only the language of instruction;
   - the same job as the tool: tutoring dialogues for a tutor, student work with human scores for a grader, item or lesson generation for a materials tool (`readme_section` and `item_provenance` show this);
   - scoring that fits the risks (rubric judge, educator rating, or a simulated learner for teaching quality; multiple choice only tests whether the model knows the content);
   - real student work and real tutoring transcripts before role-play and LLM-generated items;
   - papers and released datasets before grey literature (`venue: grey_literature`);
   - open data, then gated, then closed.
3. **Check constructs, not just topics.** For the top candidates, list the constructs each judges (the `constructs` column; definitions in `references/constructs.md`). Compare against what the risks need (for example spotting the learner's mistake, guiding without revealing the answer, fit with the national curriculum and its methods, language and reading level a grade 4 learner can follow, grades that agree with teachers, fairness across learner groups). Constructs no candidate covers are gaps. A blank `constructs` cell means no terms were recorded for that entry (common for multiple-choice or automatic-metric benchmarks), not that it judges nothing: read its summary and say "not recorded" rather than counting it as a gap.
4. **Be honest about fit.** For each pick, write one line on why it fits and one on what it misses here (for example "Kenyan primary exam questions in Swahili; multiple choice, so it tests whether the model knows the content, not how it tutors").
5. **Name the gaps and the next step.** If no entry has items from the setting, say so first. Point to `adapt-edu-rubric` for a rubric and to `score-edu-transcripts` for scoring the tool's real conversations or feedback, which is usually the most valid test. Entries with `rated_responses` true are useful for checking that team's judge before it scores real transcripts.

## Output template

```
## Setting
<one-line profile>

## Closest matches (best first)
| Benchmark | Why it fits | What it misses here | Data |
|---|---|---|---|
| <name (year)> | <role/items/language/country/curriculum/scoring> | <gap> | open / gated / closed / described only / unknown |

Considered but not shortlisted: <name: one-line reason>, ...

## Constructs these cover / don't cover
Covered: <constructs>
Not covered by this shortlist: <constructs> (say which of these other catalog entries judge, from the `constructs` column, and which no entry judges)

## Recommendation
<2-4 sentences: what to run first, what to adapt, what to build from the team's own transcripts or student work>
```

## What to check before relying on this

- Open each pick's entry (the `entry_url` column): the catalog was built with LLM assistance, and `confidence` is how sure the extraction agent was of the entry's facts (high: facts checked in the full text; medium: abstract plus dataset card; low: thin sources, some fields guessed or unknown). Treat `low` entries as leads, not facts. When `open_data` is `unknown` or `license` is blank, say the team must check access before planning on it.
- Check the license before using a dataset in a product; several education datasets are non-commercial or share-alike.
- A benchmark score is not a deployment decision. Exam accuracy says little about how a tutor teaches a struggling learner in another country, and nothing about whether learners learn.

## Where it goes wrong

- Recommending GSM8K, MATH, or MMLU for a tutor because they are popular. They test whether the model can solve problems, not whether it can teach; a model that solves every problem may still hand learners the answer.
- Treating a translated benchmark as grounded in the target setting. Translation keeps the source curriculum, methods, names, money, and examples.
- Treating a national exam set as a tutoring benchmark. It shows whether the model knows that curriculum's content in that language, which is worth checking, but not how it explains or gives feedback.
- Missing the gap: if nothing is grounded in the setting, the most useful output is saying so and pointing to the team's own transcripts.
