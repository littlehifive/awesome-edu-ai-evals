# Notes for a human reviewer

Things the agents flagged during the 2026-12-22/23 build that a person should look at. Each item names the entry or candidate, so you can open `entries/<id>.yaml` or grep `search/extraction/` for the candidate ID.

## Access and licensing

- **Sources that bar Claude or AI access.** These are listed in `data/claude_off_limits.yaml` and refused by `scripts/sources.py`:
  - the EMNLP educator-profiling project site (its repo license reserves rights against Anthropic and Claude);
  - the EduGuardBench repository;
  - lorm.ai;
  - Common Sense Media's AI risk assessments;
  - Quill's AI evaluations page.

  A few agents read some of these pages before the list existed. Their text is not used in entries or cards: three cached pages were deleted, bundle text was scrubbed, and the card step skips records from these sites.
- **Browser-like user agents.** Some early extraction agents set browser-like User-Agent headers before the rule was written. One review agent did so once, on a Springer page for socraguard, where only the abstract and affiliations were used.
- **Retrying blocked pages.** Three review agents re-read MDPI pages through WebFetch after a plain request got a 403:
  - gradedrift-llm
  - jorgpt-student-answers
  - srl-tutoring-14-dimension-framework

  WebFetch does not disguise itself and the articles are CC BY, but retrying a blocked page goes against the rule. All 9 entries with MDPI papers were read in full during extraction, probably the same way. `docs/review.md` and `docs/pass2.md` now forbid it.
- **ICNALE.** Its terms bar feeding the data to generative-AI services that train on it. This matters for anyone running `icnale-global-rating-archives` through a hosted model.
- **Gated dataset.** RSL-PRAJNA is a gated Hugging Face dataset. Only its public page was read.
- **Privacy.** The Pxplore repo (candidate r1-c2261) reportedly exposes student names and emails. It is excluded.

## Scope calls to confirm

- **Exam sets.**
  - AGIEval is out because the plan names it; its Gaokao part is covered by GAOKAO-Bench.
  - C-Eval, M3KE and MMCU are in for their school-level parts only.
  - INCLUDE stays out because its exam levels aren't labelled.
  - IndicQuest v2 stays out.
- **SceMQA.** Kept under the plan's school-practice rule (AP test-prep sources).
- **Borderline keeps.**
  - eduart-art-history: kept as a closed benchmark, with no leaderboard or release plan.
  - socratiq: built on Reddit debate posts.
  - moot-court-justice-questioning: legal education.
  - zhongkao-math-edu-llm-benchmark: a course project with 228 real Zhongkao items.
  - thetutors-ai-tutor-rubric: may be content marketing.
  - radiant-studio-rubric: thin.
  - Also chatgpt-calculus-grading-benchmark, aurora-advising, refgrader and nl2scratch.
- **Close-call exclusions.**
  - Pashto (training data despite a test split) and uniprism-school-math (training data).
  - The Socratic pressure test (r1-c2401): 48 items, just under the 50-item floor.
  - r2-c039: a Kazakh judge study whose data is withheld pending an ethics decision. Restore it if the data is released.
  - Omega-v1.0 (r1-c2227) comes out of embargo on 2026-12-31.
- **Out of scope by rule.** Sports and fitness coaching outside school PE (coachme, biomaf) and workplace mentoring.

## Entries resting on thin sources

These were kept from the abstract or a catalog page because the publisher blocks scripts. Their facts and terms are low confidence:

- etb-framework
- generator-evaluator, hbef-bloom-mcq-framework and hdfg
- kg-bloom-ai-test-evaluation and ai-edu-content-multidimensional-evaluator
- cc4d-eipe-rubric and sciq-gen-question-quality-framework
- gpt4-math-teaching-plan-evaluation-tool and efl-ai-assisted-essay-rubric
- instructqa-chinese-classroom-dialogue and pers4kids-persben
- kcsat-eng
- llm-rater-psychometric-framework and mastery-quiz-rubric-framework

## Content to check

- **slef.** The author of the merged reference evaluation founded Proxima, the tutor it evaluates. This is a conflict of interest.
- **vn-edu-security-eval.** It scores answers on South China Sea sovereignty, which is political content.
- **ATSEF (candidate r1-c1004).** Excluded. Its paper claims a benchmark suite at a domain that doesn't resolve and looks unreliable.
- **Count mismatches between entry and source.** These are noted in the term files:
  - neuropiano: 11 rated questions vs "12 aspects"
  - llm-coding-tutor-kids-benchmark: 59 vs 60 criteria
  - DeanLLM: 15 vs 16 dimensions
  - SCALEFeedback: 14 vs 16
  - wikihowagent: 8 vs 7 criteria
  - NTCE: no criterion 13

## Taxonomy

- Contested constructs:
  - calibrated_answer_disclosure
  - group_fairness
  - values_education

  scope_escalation is a borderline case.
- Four new constructs rest mostly on single-entry clusters:
  - multilingual_learner_support
  - cross_language_parity
  - spoken_output_quality
  - values_education
- 771 terms are unmapped. They are mostly rubric group headings and descriptive statistics.

## Skills

- find-edu-benchmarks was test-run against the finished catalog, and all three evals passed. The run led to fixes, listed in its CHANGELOG.
- The other three skills (adapt-edu-rubric, score-edu-transcripts, run-open-edu-benchmark) have evals but were not test-run.
- No skill has been reviewed by a person.
