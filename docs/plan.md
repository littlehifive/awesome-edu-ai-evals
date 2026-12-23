# Plan: awesome-edu-ai-evals

Decisions from the scoping interview on 2026-12-22. This repository repeats the method of
[awesome-health-ai-evals](https://github.com/littlehifive/awesome-health-ai-evals) for education,
with the fixes that project needed along the way built in from the start. Change a decision here
before building against a different one.

## Purpose

An exploratory map of benchmarks and evaluation frameworks for generative AI in education, with
attention to where the evidence comes from: low- and middle-income countries as well as high-income
ones. It covers Level 1 of The Agency Fund's four-level evaluation framework (model evaluation).
Product, user and impact evaluations (Levels 2 to 4), including RCTs and field trials of AI tutors,
are out of scope and may get their own repository. It is not a systematic review or an agreed
taxonomy, and the site says so.

## What counts as an entry

- **Benchmark**: test items plus a scoring method, released or described for reuse.
- **Evaluation framework**: a framework or rubric that defines how to judge a model's educational
  outputs or behavior, with or without a dataset.
- **Not entries**: one-off evaluation studies that release no reusable set (`study_no_release`);
  product, user and impact studies (`user_or_impact_study`, tagged in screening so a later L3/L4
  repository starts from them); governance guidance and surveys (listed as related work, not coded).

### Scope

In: a generative model plays an educational role in natural language, in text or voice. It tutors
or explains, gives feedback on or grades student work, generates or adapts learning materials and
assessment items, answers learners' or teachers' questions, or helps teachers plan and teach. Users
are learners (early childhood to adult), teachers, parents or school leaders. Includes
pedagogical-dialogue benchmarks, tutoring and feedback quality, LLM grading, question generation,
safety and bias in student-facing use, and frameworks or rubrics for judging any of these.

Out: educational data mining with no generative model (knowledge tracing, dropout prediction,
learning-analytics dashboards), AI-text and plagiarism detection, proctoring, and general reasoning
or knowledge benchmarks not built for education (GSM8K, MATH, MMLU).

### Edge cases

- **Exam and curriculum question sets.** In: item sets taken from real K-12, national
  school-leaving or curriculum sources (M3Exam, IndoMMLU, ENEM, GAOKAO-Bench, ARC), and
  teacher-certification or pedagogy exams. Out: general suites where school content is a slice
  (MMLU, AGIEval, BIG-bench), university-entrance and professional exams outside education (LSAT,
  bar, GRE, and medical, nursing and legal exams, which the health catalog covers), and math or
  reasoning sets not drawn from exams or curricula (GSM8K, MATH).
- **Essay scoring and short-answer grading.** In: datasets of student work with human scores or
  feedback, released for reuse, where the task is grading or giving feedback; frameworks and rubrics
  for judging AI feedback. Datasets released before 2019 (ASAP, SemEval-2013) only if they are used
  to evaluate LLMs. Out: papers that train a non-generative scorer on existing data
  (`model_or_method`) and one-off LLM-grading studies that release nothing new.
- **Images and audio.** In: items with images or audio when the task is educational and the model's
  output is language or a score (diagram questions, grading a photographed worksheet, voice
  tutoring, speech recognition of children's reading for reading-assessment tools). Out: vision
  tasks with no educational output (handwriting OCR, diagram parsing), general visual-reasoning
  suites not drawn from exams or curricula, and video-lecture understanding.
- **Grey literature.** A blog post, report or program page is an entry when it describes items or a
  rubric in enough detail to reuse or learn from (named criteria, item counts, how scoring works).
  "We evaluated it internally" is `too_thin`. When a paper or dataset describes the same evaluation,
  the paper or dataset is the entry and the post is a link.
- **Time window.** 2019 onward, plus older datasets still used to evaluate LLMs (`pre_2019`).

### Edge cases settled at checkpoint 1

The calibration agents raised these; the defaults below were proposed in the screening PR and
apply from extraction on.

- **Reasoning sets drawn from real school sources.** In when the items were collected from real
  school curricula, textbooks, workbooks or school practice platforms (TabMWP, FineMath, Conic10K),
  even if the paper calls itself a reasoning benchmark. Out when items are generated and only
  "curriculum-inspired", or translations of GSM8K-style sets.
- **University-entrance exams taken by school leavers** (SAT, ACT, and national ones such as
  Gaokao, ENEM, the Vietnamese and Indonesian exams) count like school-leaving exams. Graduate and
  professional admission and licensing exams (GRE, GMAT, LSAT, bar, medical) stay out.
- **Higher education.** University course items count when the model plays an educational role on
  them (grading, feedback, tutoring, explaining) and the items or scored work are released. A bare
  university exam question set used only as a knowledge test is out, except a national education
  exam of a school or university system (Brazil's ENADE, China's College English Test).
- **Released datasets that fit an in-scope task count even when their paper tested no generative
  model**: student work with human scores, children's read-aloud or learner speech with expert
  scores, textbook question answering. Record the original evaluation in `eval_methods` and say in
  `provenance.notes` that no generative model was tested.
- **Child safety.** Benchmarks of chatbot safety for child users count as safety entries
  (`readme_section: safety`) even outside a classroom, since children are learners of school age.
- **Simulated learners.** Evaluations of LLMs playing students (for teacher training or tutor
  testing) count; the educational role is the simulated learner's. They count even when the items
  come from a general set such as GSM8K, since what is judged is the simulated learner.
- **Teaching materials in other forms.** A model that turns a natural-language request into teaching
  material in another form (a geometry diagram as code, slides, a worksheet layout) counts.
- **Synthetic learner errors.** Items with simulated learner errors (made-up essays with planted
  mistakes, generated misconceptions) count; record them as `llm_generated` or `programmatic`.
- **Text simplification and readability.** In when aimed at learners: adapting learning materials
  to a grade or CEFR level, graded readers, explanations for students. General simplification
  (plain-language news, medical or legal text for adults) is out.
- **Mirrors and vendor samples.** A Hugging Face mirror or re-upload folds into the original entry
  (`mirror`). A commercial listing that shows a few sample rows and sells the rest is `too_thin`.

## What each entry records

As in health: facts are recorded, labels are derived. The health schema carries over (identity,
links, license, open data, geography, origin, facets, card, signals, provenance), with these
education values.

- `readme_section` (main focus, first that applies): `frameworks`, `voice`, `safety`, `tutoring`,
  `assessment_feedback`, `teaching_materials`, `multilingual_regional`, `knowledge_exam`,
  `learner_qa`. The role categories come before `multilingual_regional`, so a tutoring set in Hindi
  is filed as tutoring; the language and origin filters still find it.
- `subjects` (replaces `health_areas`, one to four): `math`, `science`, `reading_literacy`,
  `writing`, `language_learning`, `social_studies`, `computer_science`, `socioemotional`,
  `pedagogy`, `multi_subject`, `any_subject` (frameworks not tied to a subject), `other_subject`.
- `education_levels` (new; UNESCO ISCED 2011): `early_childhood` (0), `primary` (1),
  `lower_secondary` (2), `upper_secondary` (3), `higher_education` (5-8), `adult_vocational`
  (4 and adult literacy, TVET), `unspecified`. A source that says only "K-12" gets primary, lower
  secondary and upper secondary.
- `intended_users`: `learner`, `teacher` (including tutors and teacher trainees),
  `parent_caregiver`, `school_leader`, `unspecified`.
- `item_provenance`: `real_user_queries`, `educator_written`, `learner_written` (questions learners
  wrote for the benchmark), `exam_questions`, `curriculum_textbook`, `student_work` (essays and
  answers produced as schoolwork, to be graded), `human_teaching_transcripts` (recorded or logged
  human tutoring and classroom sessions), `role_play` (crowdworkers or teachers acting out
  dialogues), `llm_generated`, `adapted_dataset`, `web_forum`, `not_applicable`, `unknown`.
- `builder_types`: `academic`, `industry_lab` (AI model companies), `implementer` (organizations
  that run education programs or deploy edtech: NGOs, edtech companies, school networks),
  `research_or_funder` (foundations, research nonprofits and consultancies that build or fund
  evaluations: Hewlett, The Learning Agency, Ai2, Fab AI), `government` (including ministries and
  national assessment bodies), `multilateral`.
- `eval_methods`: `mcq_exact_match`, `automatic_metric` (including agreement with human scores:
  QWK, correlation), `trained_scorer` (reward models, fine-tuned scorers), `rubric_llm_judge`,
  `educator_rating` and `annotator_rating` (health's `expert_human_rating`, split because whether
  teachers rated matters here), `simulated_learner` and `human_role_play` (health's
  `simulated_multi_turn`, split), `real_user_data`.
- `rated_responses` (new): whether the release includes human ratings of tutor or model responses,
  usable to check an automatic judge against people (feeds the `score-edu-transcripts` skill).
- `modality`: `text`, `voice`, `image`.
- `curricula` (new): whose curriculum or standard the items or reference answers follow ("Kenya
  CBC", "Common Core", "CBSE"), or null.
- `found_via` (derived): the search track that first found the entry, so the About page can report
  where education evaluations get published.

The anchor entries (13, written from full text before screening) led to the splits above, a
grade-to-ISCED rule, a headquarters rule for companies' countries, and clearer `localization`,
`adapted_from` and staged-release rules (schema/README.md).

Check after the first extraction batch (about 100 candidates): if `other_subject`, `unspecified` or
`unknown` passes about 10% for any field, revise the values before the remaining batches, then
freeze the schema.

**Derived on the site**: World Bank income group (pinned `data/countries.csv`), WHO region, origin
label (LMIC, adapted, translated only, high-income, global, unknown), research vs practice.

## Search

Logged and re-runnable, as in health. Every query, date and hit count is in `search/`.

1. **arXiv**: every abstract matching LLM terms and education terms since 2019, through arXiv's
   own API (about 10,700 papers), plus assessment words without an education word and children's
   reading speech recognition. paperclip, health's full-text search, now allows 30 searches a
   day, so its 16 searches run before the cap are kept and the other 66 were dropped; paperclip
   is still used to read full text, which has no cap.
2. **OpenAlex**: keyword queries (core, frameworks, LMIC, multilingual, tutoring, feedback and
   grading, safety, voice, surveys) plus forward citations of the anchor benchmarks.
3. **Hugging Face and GitHub**: education evaluation datasets and repositories.
4. **Survey reference lists**: surveys are screened first, in a small run, and their references
   are pulled before the main screening, so screening happens once.
5. **Grey literature**, swept by Claude agents and bounded: about 40 organizations chosen in advance
   (below), 20 logged open-web queries weighted to practice and LMIC settings, one hop of
   snowballing (a new organization only if one of its items became an entry, at most 15 added), at
   most 5 tool calls per organization and about 300 in all. Finds become records and go through the
   same screening.

Kaggle is not searched in v1. Kaggle datasets that have a paper or a Hugging Face copy arrive
through the other tracks.

Papers and released datasets rank above grey literature: grey-literature entries carry
`venue: grey_literature` and a badge, and the catalog's default order, "Start here" and the
find-benchmarks skill put entries with a paper or released dataset first. Headline counts report
grey-literature entries separately.

### Anchor entries

Hand-checked first, used as reference examples for the extraction agents and as citation anchors:
MathDial, CIMA, MRBench (BEA 2025 shared task), TutorEval, MathTutorBench, the pedagogy benchmark
built from Chilean teacher exams, Google's LearnLM pedagogy evaluation, ASAP-AES, PERSUADE 2.0,
M3Exam, EXAMS.

### Grey-literature seed organizations

Edit this list before the sweep.

- **Implementers, global**: Khan Academy, Eedi, Duolingo, Carnegie Learning, Quill.org, CK-12,
  Amira Learning, TeachFX, MagicSchool.
- **Implementers, LMIC**: Rising Academies (Rori), Rocket Learning, Pratham, Sikshana Foundation
  (Shiksha Copilot), Wadhwani AI, ConveGenius, Central Square Foundation, Siyavula, Youth Impact,
  M-Shule, Eneza Education, EIDU, NewGlobe, Imagine Worldwide, Learning Equality.
- **AI labs**: Google (LearnLM), OpenAI, Anthropic, Microsoft Research.
- **Assessors and research groups**: Common Sense Media, Digital Promise, ISTE, EdTech Hub, The
  Learning Agency, Leanlab Education, AI for Education, Stanford SCALE, Learning Engineering
  Virtual Institute.
- **Funders and multilaterals**: Gates Foundation, Jacobs Foundation, UNESCO, UNICEF, World Bank,
  J-PAL, Global Partnership for Education, IDinsight.

## Who does what

OpenAI handles high-volume, single-shot jobs over text already in hand. Claude handles anything
that needs tools or judgment.

| Stage | Who |
|---|---|
| Search, dedup | scripts |
| Calibration set: about 200 records sampled from the search (LMIC and non-English oversampled), labelled by hand before any screening | Claude (main session) |
| Screening pass 1 | OpenAI gpt-6-luna, Flex |
| Screening pass 2 (strict) | gpt-6.1-terra if it agrees with gpt-6.1-sol on 95% or more of the calibration set, otherwise sol; Flex. Result: sol (terra agreed on 87.8% and kept fewer entries); see `docs/screening-decisions.md` |
| Spot-check of about 200 exclusions | Claude agents |
| Full-text check of exclusions with open full text, added after the spot-check found entries whose release only the full text shows | gpt-6.1-sol, Flex |
| Source bundles: each candidate's paper, dataset card and README fetched once into a cache | script |
| Extraction | Claude Sonnet agents, parallel waves |
| Review of low-confidence, flagged and LMIC-excluded decisions | Claude Opus agents |
| Pass-2 terms | Claude Sonnet agents |
| Cards, one pass with all fields, after review | OpenAI gpt-6.1-sol, Flex |
| Clustering and term mapping | OpenAI embeddings; gpt-6.1-sol on Flex |
| Taxonomy proposer, challenger, reconciliation | Claude Opus agents |
| Site, README, skills | Claude (main session) |

### Budget

OpenAI: about $80, a little over is acceptable. Projected $35-55. Health spent an estimated $50-70,
mostly on card passes that ran at full price after stuck batches and sent every source twice.

- Flex tier (batch prices, minutes instead of hours) for every call; Batch API as the fallback;
  nothing at standard price.
- The fixed prompt goes first in every request, so it is billed at the cached rate.
- A committed `costs.csv` ledger records tokens and dollars for every run. Before each submit, a
  script prints the projected cost, and it refuses to run past a cumulative $85 unless overridden.

Claude agents run on the maintainer's Claude Code limits and do the extraction, review, terms and
taxonomy work.

## Lessons from the health build, designed in

| In health | Here |
|---|---|
| Survey references added after screening, so a second screening wave | Surveys screened first; one main screening run |
| Records with no title shared one ID and broke a batch | Ported fixed `dedup.py` |
| Stuck batches re-run at full price | Flex tier |
| First pass dropped public LMIC datasets as training data; rescue pass | Calibration set before the full run |
| Extraction misapplied `too_thin` and `not_found`; free-text `reconsider.txt` | Pilot batch reviewed in full; structured `needs_review` flag in the log |
| Schema changed mid-extraction | Schema frozen after the pilot |
| Second card pass re-sent every source | One card pass with all fields |
| Done-sets lived in gitignored files | Ported scripts read committed indexes |

## Taxonomy

As in health: cluster pass-2 terms, then a **proposer** (learning sciences and educational
measurement) drafts constructs and a **challenger** (a teacher in a low-resource public school:
large mixed-ability classes, few devices, a home language that differs from the language of
instruction, a national curriculum and exams) argues against merges, splits and constructs that
assume one-to-one devices, English or a US curriculum. Disagreements and resolutions go in
`taxonomy/decisions.md`; every term mapping records a match type and agreed or contested status.

## Site

The health site's structure and aesthetic (catalog, constructs, compare, glossary, about, map;
Source Serif 4 and Source Sans 3; warm paper; hairlines; 3px radius), named "awesome edu ai evals",
in a brick palette:

- Light: accent `#9c2f28`, accent-ink `#7b231e`, accent-soft `#f6e8e5`; ramp `#ebe9e3 #f2d9d4
  #e3aea5 #cc7a6e #a84a3f #7c2c25`; series red `#9c2f28`, slate blue `#2f6690`, ochre `#9a7412`.
- Dark: accent `#ec9a8f`, accent-ink `#f3b8af`, accent-soft `#3a2321`, on-accent `#2a0f0c`; ramp
  `#26292d #4a2c2a #6f3b35 #9c5046 #cb7a6d #efb1a6`; series `#ec9a8f #8bbbe3 #e0b858`.
- Every pair passes WCAG AA. The compare view drops health's orange and green, which sit too close
  to red or fail for red-green colorblind readers.

"Start here" lists widely used entries, LMIC-built entries, and a "Built by implementers" set
chosen after extraction. Hosted on the maintainer's personal Vercel account, with the same
`vercel.json`, analytics and headers.

## Skills

Built last, from the finished catalog, with evals. Plugin `edu-ai-evals`, owner The Agency Fund:

- `find-edu-benchmarks`: recommend entries and constructs for a tutor or teacher tool, its users,
  grades, subjects, country, language and curriculum, and name the gaps.
- `adapt-edu-rubric`: localize a tutoring, feedback or grading rubric.
- `score-edu-transcripts`: apply an open rubric to a team's own tutoring transcripts or AI feedback.
- `run-open-edu-benchmark`: run an open dataset through an existing harness.

## Workflow and checkpoints

One branch per stage (`setup`, `search-screening`, `extraction`, `terms-taxonomy`, `cards-site`,
`skills`). Claude commits as it goes, then pushes and opens a PR at each checkpoint with counts,
samples and cost to date. The maintainer merges.

Checkpoints:

1. After screening: counts plus a sample of kept and dropped records.
2. After the first extraction batch: the facet check above.
3. After the taxonomy draft.
4. Before deploying.
