# Entry schema

Each benchmark or evaluation framework is one file, `entries/<id>.yaml`, validated against `entry.schema.json` by `scripts/validate.py`. Record facts as the source states them. Don't infer labels such as "LMIC", "WHO region", "research vs practice" or "where it was found": the build scripts derive those from the facts.

## Example (fictional)

```yaml
id: example-swahili-tutor-dialogues
name: Example Swahili Tutor Dialogues
kind: benchmark
year: 2025
summary: 1,200 math tutoring conversations from a WhatsApp tutor used by primary pupils in Kenya and Tanzania, in Swahili and English, with tutor turns rated by teachers on a six-item pedagogy rubric.
readme_section: tutoring
links:
  paper: https://arxiv.org/abs/2501.00000
  arxiv: "2501.00000"
  huggingface: [example-org/swahili-tutor-dialogues]
  code: https://github.com/example-org/swahili-tutor-dialogues
license: CC-BY-4.0
open_data: open
geography:
  item_languages: [Swahili, English]
  item_origin_countries: [KEN, TZA]
  rater_countries: [KEN]
  localization: native
  lead_institution_countries: [KEN, USA]
  curricula: [Kenya CBC]
origin:
  builder_types: [implementer, academic]
  item_provenance: [real_user_queries]
  venue: preprint
facets:
  subjects: [math]
  education_levels: [primary]
  intended_users: [learner]
  eval_methods: [educator_rating, rubric_llm_judge]
  rated_responses: true
  modality: [text]
  size: 1,200 conversations (9,400 tutor turns)
provenance:
  records: [r_0a1b2c3d4e]
  extracted: 2027-01-05
  read_full_text: true
  confidence: high
```

## Fields

**id**: lowercase slug of the name, e.g. `mathdial`, `m3exam`, `persuade-2`.

**kind**: `benchmark` (test items plus a scoring method, released or described for reuse) or `eval_framework` (a framework, rubric or taxonomy for judging a model's educational outputs, with or without data). A framework that ships a dataset, like MRBench with its eight-dimension taxonomy, is a `benchmark`; its dimensions are captured in pass 2.

**year**: year of first public release (preprint, dataset, competition or report). For data released in stages (a competition, then the full corpus, then the paper), the year the first part of the items went public; give the later dates in `provenance.notes`.

**summary**: one plain sentence: what the items are, how many, from where, for whom, and how outputs are scored.

**readme_section**: the entry's main focus, shown as "Main focus" on the site. Use the first that applies:
1. `frameworks`: kind is `eval_framework`.
2. `voice`: items are spoken or the model is evaluated on audio (speaking practice, reading aloud, voice tutoring, speech recognition of learners).
3. `safety`: the main purpose is student safety, harmful or age-inappropriate content, bias or fairness (including bias in grading), or misuse.
4. `tutoring`: pedagogical dialogue: tutoring, Socratic guidance, hints, diagnosing or remediating misconceptions and mistakes, simulated students; also single-turn items scored on pedagogical moves (guiding without giving the answer away, identifying the mistake), and judging tutor responses on such moves. Single-turn learner questions scored only on correctness or helpfulness are `learner_qa`.
5. `assessment_feedback`: grading, scoring or giving feedback on student work (essays, short answers, solutions, code).
6. `teaching_materials`: generating or adapting questions, quizzes, lesson plans, explanations-as-materials or texts at a reading level; and feedback or coaching for teachers on their teaching.
7. `multilingual_regional`: whatever remains with items in a language other than English, or items that come from or are built for a country or region outside North America, Western Europe and Australia. This is about the items, not the authors.
8. `knowledge_exam`: exam and curriculum knowledge questions scored against an answer key, including teacher pedagogy exams.
9. `learner_qa`: everything else, mostly open-ended answers to learners' questions and explanations.

**featured**: set by hand for entries listed under "Start here".

**adapted_from**: ids of catalog entries whose items or framework this one reuses, translates, adapts or extends, whichever team made it. A later release with new items is its own entry with `adapted_from` (BEA 2025 lists MRBench); a re-release of the same items belongs to the same entry.

**links**: whatever exists. `huggingface` is a list of dataset IDs (`org/name`). `arxiv` is the bare ID as a quoted string; `pmcid` is a PMC ID like `PMC1234567`. `report` is a report, blog post or program page that describes the evaluation; `website` is a project or leaderboard site. `paper` is the best full-text link: when the published version is paywalled, an open preprint (Zenodo, SSRN, an author copy) is fine, with the DOI in `doi`.

**license**: the dataset license as an SPDX-style string (`CC-BY-4.0`, `MIT`, `Apache-2.0`, `CC-BY-NC-SA-4.0`), `custom` for a bespoke license (including competition rules), or null if none is stated.

**open_data**: `open` (downloadable without approval), `gated` (needs sign-up, approval, a data agreement or competition registration), `closed` (not released), `described_only` (a framework or rubric whose criteria are given in the paper or report, with no dataset of items released), `unknown` (no release link or access statement found). For an `eval_framework`, use `described_only` when the rubric itself is published and `closed` only when even the criteria aren't; for a `benchmark`, `closed` means the items exist but weren't released. Set `open` or `gated` only from a download link or access statement you have seen.

**geography**
- `item_languages`: English names of the languages the items are written or spoken in (`English`, `Mandarin Chinese`, `Swahili`). Translations count. Code-switched items list both languages. When the sources don't say, write `UNKNOWN` (as for countries) and say so in `provenance.notes`; don't assume English from the paper's language.
- `item_origin_countries`: ISO 3166-1 alpha-3 codes for where the questions, dialogues, essays or exams came from (the exam's country, the school's country, the platform's users' country). Use `GLOBAL` for items with no country origin (written to be general) and `UNKNOWN` when the source doesn't say. Dialogues role-played on crowd platforms (Prolific, Mechanical Turk) take the role-players' location only if the source states where they were based; a list of nationalities alone is `UNKNOWN`, with the nationalities in `item_origin_note`. Use `item_origin_note` for anything that needs a sentence.
- `rater_countries`: where the people who wrote rubrics, reference answers or ratings were based; if the source gives only their nationality, record that and say so in `provenance.notes`. Omit if not stated.
- `localization`: about the geographic, cultural and language setting only. `native` (items created in and for that setting, including earlier datasets reused in the same setting, which `adapted_from` and `item_provenance: adapted_dataset` record), `adapted` (items moved to a new setting beyond translation, such as exam items translated and stripped of country-specific content), `translated` (translated only), `mixed` (subsets differ), `unknown`.
- `lead_institution_countries`: country codes of the first and last authors' institutions (or the releasing organization), as the paper gives them. When it gives no location for a company or nonprofit, use the organization's headquarters country.
- `curricula`: whose curriculum, standard or exam the items or reference answers follow, as the source names it (`Kenya CBC`, `Common Core`, `CBSE`, `Gaokao`, `Chile teacher evaluation`). Leave empty when the source names none; don't infer one from the country.
- `subsets`: language or country subsets with their own facts, when a benchmark has them: `name`, `languages`, `countries`, `localization`, and `size` (free text, such as `1,164 questions, 453 with images`).

**origin**
- `builder_types`: `academic`; `industry_lab` (AI model companies and their research labs); `implementer` (organizations that run education programs or deploy edtech to learners or teachers: NGOs, edtech companies, school networks, nonprofit platforms such as Khan Academy); `government` (ministries, national assessment bodies, public universities acting as an exam authority); `research_or_funder` (non-university organizations that build or fund evaluations without running programs for learners or training frontier models: foundations, research nonprofits and consultancies such as the Hewlett Foundation, The Learning Agency, Ai2, Fab AI); `multilateral` (UNESCO, UNICEF, World Bank and similar). `individual` (a person with no stated affiliation, typical of Hugging Face and GitHub uploads).
- `item_provenance`: where the items came from:
  - `real_user_queries`: messages or sessions from a deployed AI service, such as logs of a live tutor;
  - `educator_written`: written for the benchmark by teachers, tutors or subject experts;
  - `learner_written`: questions or prompts written for the benchmark by learners or community members;
  - `exam_questions`: taken from real school, national, entrance or teacher-certification exams;
  - `curriculum_textbook`: taken from textbooks, curricula, open courseware or exercise banks;
  - `student_work`: essays, answers, solutions or code produced by students as schoolwork, to be graded or given feedback;
  - `human_teaching_transcripts`: recorded or logged human teaching, such as classroom audio transcripts or human-human tutoring chats;
  - `role_play`: dialogues acted out for the benchmark, such as crowdworkers or teachers playing tutor and student, or a teacher tutoring an LLM-simulated student;
  - `llm_generated`;
  - `researcher_written`: written or assembled by the authors or their annotators, who are not described as educators;
  - `programmatic`: generated by templates, rules or code rather than by people or a language model;
  - `adapted_dataset`: taken or changed from an earlier dataset;
  - `web_forum`: public Q&A sites and homework-help forums;
  - `not_applicable`: frameworks with no items;
  - `unknown`.
- `venue`: `peer_reviewed` (journal or peer-reviewed proceedings, including ACL workshops such as BEA), `preprint`, `grey_literature` (reports, blog posts, program pages, competition pages, dataset cards only). A grey-literature entry needs `links.report` or `links.website`.

**facets**
- `subjects`: one to four. `math`, `science`, `reading_literacy` (reading, comprehension, early literacy), `writing` (composition, essays, argumentation), `language_learning` (learning a second or foreign language), `social_studies` (history, geography, civics, economics), `computer_science` (programming and computing), `socioemotional` (social-emotional learning, wellbeing in school), `pedagogy` (knowledge of teaching itself, as in teacher exams), `multi_subject` (spans several named subjects, as exam suites do), `any_subject` (a framework or rubric not tied to a subject; don't combine it with others), `other_subject` (arts, physical education, vocational subjects). `unspecified` only when the sources don't say (an abstract-only entry); don't combine it with others.
- `education_levels`: UNESCO ISCED 2011 levels the items are for. `early_childhood` (ISCED 0), `primary` (1), `lower_secondary` (2), `upper_secondary` (3), `higher_education` (5 to 8; university and college), `adult_vocational` (4 and non-formal adult learning: adult literacy, technical and vocational training, adults learning a language outside school), `unspecified`. Map by the school stage the source names: elementary or primary school is `primary`; middle school, junior high or junior secondary is `lower_secondary`; high school or senior secondary is `upper_secondary`. When it gives only grades: 1 to 5 `primary`, 6 to 8 `lower_secondary`, 9 to 12 `upper_secondary`, listing every level a range touches. A source that says only "K-12" gets `primary`, `lower_secondary` and `upper_secondary`. Crowdworkers standing in for learners don't make an entry `adult_vocational`; use the level the items are written for. `unspecified` can't be combined with other levels.
- `intended_users`: who the evaluated system is meant to serve, as the source states or clearly implies: `learner`, `teacher` (including tutors, teaching assistants and teacher trainees), `parent_caregiver`, `school_leader`, `unspecified`. A grading tool serves `teacher`; a tutor serves `learner`.
- `eval_methods`: `mcq_exact_match` (multiple choice or exact match with an answer key), `automatic_metric` (BLEU, ROUGE, BERTScore, F1, and agreement with human scores such as QWK or correlation), `trained_scorer` (a model trained to score outputs, such as a reward model or fine-tuned classifier), `rubric_llm_judge` (a prompted LLM grades against a rubric or reference), `educator_rating` (teachers, tutors or education experts rate outputs), `annotator_rating` (trained annotators, crowdworkers or researchers who are not educators rate outputs), `simulated_learner` (an LLM plays the student in a multi-turn dialogue), `human_role_play` (people play learners in live dialogue with the model), `real_user_data` (scored on real learners' or teachers' sessions).
- `rated_responses`: `true` when the release includes human ratings or labels of tutor or model responses (not only scores of student work), so it can be used to check an automatic judge against people, as MRBench's annotated tutor responses can. `false` otherwise, including when ratings were collected but not released.
- `modality`: `text`, `voice` and/or `image`.
- `size`: free text, e.g. `12,723 questions` or `2,861 tutoring conversations`.

**card**: filled in one pass by `scripts/build_cards.py` from the paper, dataset card, README or report: `task` (what the model has to do), `items_built` (how the items were made), `example` (one item quoted from the source), `scoring` (how an output becomes a score), `judge` (who or what scores), `scale`, `validation` (how the judging was checked against people), `score_meaning` (what the scale levels and the final number mean), `annotation_process` (how many raters or grader runs scored each item, their training, the stages, and how disagreements were settled), `results` (the headline result at release) and `limitations` (the authors' own), plus the `sources` read and the `extracted` date. An empty string means the sources don't say. The site shows these on the entry page in the same order for every entry.

**signals**: filled by `scripts/fill_signals.py` (citations from OpenAlex, Hugging Face downloads, GitHub stars). `uptake` lists model reports or leaderboards that use the benchmark, recorded only where a source says so.

**provenance**: the screening record IDs this entry came from (empty for entries added by hand), the extraction date, whether the full text was read, and confidence (`high`: facts checked in the full text; `medium`: abstract plus dataset card; `low`: thin sources, some fields guessed or unknown). Put anything uncertain in `notes`.
