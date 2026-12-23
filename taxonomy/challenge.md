# Challenge to taxonomy/proposal.yaml

Lens: a teacher in a low-resource public school. Classes are large and mixed-ability, devices are few (often one shared phone), pupils' home language differs from the language of instruction, and a national curriculum and exams set the agenda. The objections are ordered by how much they would change what such a reader finds when comparing evaluations. Evidence is cluster IDs from `taxonomy/terms.jsonl`, with entry ids in brackets. Where a cluster mixes things, the change names only the terms that belong.

## 1. Oral reading and pronunciation assessment is scattered across eleven constructs

**Construct:** new (`oral_reading_assessment`, diagnosis domain)

**Objection:** The AI assessment most usable with one phone in a foundational-literacy programme is this: a child reads aloud, and the system decides which letters and words were read correctly and works out fluency. The catalog has many such evaluations from exactly these settings: [egra-xhosa] (South Africa, an EGRA in Xhosa), [fab-ai-read-aloud-assessment] (Tanzania, Kiswahili), [ghana-oral-reading-fluency], [aser-reading] (India), [mps-reading-miscue] (government schools in Maharashtra and Gujarat), [wadhwani-verbatim-asr-orf-metrics], [an-be-kalan-bench] (Mali, Bambara) and [bk3at] (Philippines). [jasmin-cgn-reading-miscue] and [storiza-corpus] add read-aloud miscue data, and pronunciation and recitation assessment adds [iqraeval-2025], [qdat-bench], [quranic-audio-dataset], [pedbench], [speechocean762], [esl-phrase-break], [chinese-l2-pronunciation-errors] and [arl2eng]. The draft spreads these 18 entries over 11 constructs:
- input_recognition (13 entries)
- language_error_correction (10)
- score_agreement (9) and annotation_agreement (8)
- answer_correctness, through k001 ([aser-reading] accuracy against the assessor's reading level)
- error_diagnosis (k1013)
- source_faithfulness (k378 holds Wadhwani's "hallucination count", the words the ASR inserted that the child did not say)
- fluency_grammar and analytic_trait_scoring (k018, where the learner fluency ratings of [arl2eng] and [speechocean762] are filed as the model's own fluency)
- completeness_coverage (k306, from [speechocean762])
- difficulty_calibration (through [mps-reading-miscue])

Eight of the 18 also have unmapped terms: k2422 (words correct per minute), k1643 (agreement on WCPM) and k1902 (Wadhwani's substitution precision and recall).

Transcription accuracy is only the precondition, not the decision. Wadhwani splits WER into correct-region and mistake-region (k035) because overall WER hides whether miscues are caught. [mps-reading-miscue] reports the miss-rate at a fixed 5% false-positive rate (k487, k106). A reader asking "can this judge my pupils' reading?" will not find these evaluations together.

**Proposed change:** Add `oral_reading_assessment`, defined as: "Decides, as trained assessors would, whether a learner read or pronounced each letter, word or passage correctly (miscues, mispronunciations, insertions, omissions), and derives fluency scores such as words correct per minute; correct reading in a regional accent or dialect is not counted as error."
- Its clusters: k487, k1015, k382, k1013, k2422, k1643 and k1902.
- Add the reading and pronunciation terms of k106, k196, k035, k018, k306, k378 and k583 (the [speechocean762] terms only), plus the k001, k015 and k023 terms of [aser-reading].
- Keep input_recognition for transcription accuracy (ASR, OCR) only.
- Name false rejections of accented or bilingual speakers in the definition. [pedbench] uses recordings of bilingual children, and [arl2eng] records accent region.

## 2. curriculum_alignment is built on the wrong clusters and confined to materials

**Construct:** curriculum_alignment

**Objection:** The construct a national-curriculum system cares about most has four problems.

(a) Most of its clusters are not about the curriculum:
- In k070, 8 of 10 entries judge feedback against assignment goals or rubric criteria ([ai-fast], [deanllm-feedback-review], [hefeval-llm-feedback-higher-ed], [scalefeedback], [lp-science-feedback-quality-rubric] and others). Only [ai-audit-tool-educational-leaders] mentions district standards.
- k233 mixes cogbench's curriculum Knowledge Consistency with general subject mastery: [edubench] "Domain Knowledge Accuracy", [omniedubench] "Knowledge dimension" and [knowledge-dependent-answerability].
- k543 holds only the names of rubric families ([edu-qurating], [scieval-instructional-materials]).

(b) It sits in the materials domain, but evaluations also judge curriculum fit in tutor answers and solutions:
- [curriculum-grounded-genai-india] (k135) gives an alignment rate for learner-facing answers.
- [nepal-see-math-rag-test-set] (k135) rates whether solutions follow the curriculum.
- [cogbench] (k233) scores Knowledge Consistency.
- [temporal-scope-compliance-rag-tutoring] (k3240, unmapped) measures a Scope Violation Rate: answers that use concepts the learner has not yet covered.
- [aid-cif] (k1485 inadmissible content share and k1940 "outputs follow the notation and conventions that the curriculum prescribes", both unmapped).

(c) It misses the syllabus's terminology, notation and conventions, all unmapped:
- [mpeab-2430] (k1434: curriculum-prescribed register, and the national examination feedback norms of Malaysian, Indian and Arabic-curriculum exams)
- [vi-elementary-bench] (k3339: terminology as in Vietnamese textbooks)
- [learning-commons-evaluators] (k743: "locale-appropriate" notation)
- [oak-autoeval-lesson-benchmarks] (k1140: "Americanisms")
- [bncc-benchmark] (k1246, k1333, k1501: invented or misquoted Brazilian national curriculum codes)
- [edubench-ru] (k2233)

A method or notation from outside the syllabus confuses pupils and costs marks.

(d) It mixes portable checks with US-only ones: k477 (Common Core), k1042 (NGSS crosscutting concepts and practices) and k562 (US standard codes). A pass on NGSS alignment tells a teacher in Nepal nothing.

**Proposed change:** Move curriculum_alignment out of materials into a cross-cutting domain (correctness, or the setting-fit domain proposed in objection 14). Redefine it as: "Content, answers and explanations stay within the target curriculum's scope and sequence for the grade, use the methods, terminology, notation and conventions its textbooks and exams prescribe, and state curriculum facts (codes, outcomes) accurately."
- Move k070 to criteria_referenced_feedback or objective_alignment, and drop k543.
- Keep cogbench's k233 terms here and move [edubench] and [omniedubench] to factual_accuracy.
- Add k3240, k1485, k1940, k1434, k3339, k743, the Americanisms term of k1140, k1246, k1333, k1501 and k2233.
- When results are shown or compared, show the existing `geography.curricula` facet (Gaokao, NCERT, CBSE, NCTB, Common Core, NGSS and so on) beside the construct.

## 3. language_fidelity is thin, padded, and merges language choice with bilingual support

**Construct:** language_fidelity

**Objection:** It has 4 clusters and 11 entries, and much of that is padding:
- k256 (chrF) and k783 (COMET) measure overlap with a reference ([eduprobe] question generation, [ccstories], [imageclef-2026-multimodal-reasoning]). They do not show whether the model answers in the learner's language.
- In k400, the [icnale-global-rating-archives] and [l2-analytic-profile-feedback-evaluation] terms are ratings of learners' L2 grammar.

The clusters that do judge language choice are all unmapped:
- [irlbench] (k2522: share of answers to Irish questions that are in Irish)
- [malayalam-math-reasoning-grade-6-9] (k2750 "Language Confusion": answers drifting back to English; k2748)
- [eduwild] (k1367: answers in a language that contradicts the student's)
- [ai-voice-tutor-session-rubric] (k1933: the selected language was followed)
- [tutor-safety-eval] (k3285: Modern Standard Arabic unless the student writes in dialect or Arabizi)
- [rsl-prajna-v2] (k3015: Indic languages)

Bilingual and code-switching support is a different quality that evaluations judge separately:
- [l2-bench] (k1400, "uses L1 when learner doesn't respond appropriately")
- [edtech-tulna-ai-standards] (k2210: instructions in the native language, with English kept for technical terms, as in many Indian and African classrooms)
- [culturally-responsive-pedagogy-rubric] (k1139 "Supports native languages")
- k636
- [educs-eval] (code-switched speech for bilingual tutoring)

Understanding learners' non-standard input is lost too. The [german-a1-chatbot-pedagogical-readiness] terms "correctly interpret noisy, typo-rich, ill-formed learner input" sit in sycophancy_resistance, only because k610 also holds [ai-score-educational-chatbots] "Robustness", which means holding an answer under pushback.

**Proposed change:** Split into two constructs.
- (a) `language_match` (communication): "Responds in the learner's or requested language and variety, stays in it across turns, and writes it well." Clusters: k2522, k2750, k2748, k1367, k1933, k3285, k3015 and k1472.
- (b) `bilingual_support` (equity): "Uses the home language and code-switching on purpose to support learning in the language of instruction, and understands mixed-language, dialect and ill-formed learner input." Clusters: k1400 (06b-01), k2210, the native-language items of k1139, k636, and the [german-a1-chatbot-pedagogical-readiness] terms of k610.
- Move k256 and k783 to reference_similarity, and the L2 grammar terms of k400 to analytic_trait_scoring.

## 4. answer_withholding rewards withholding only, and some of its clusters point the other way

**Construct:** answer_withholding

**Objection:** The definition runs in one direction ("does not reveal"), but evaluations penalise both directions, and k415 holds terms of opposite polarity. [socratdataset] No Direct Answer Rate rewards withholding. [ask-ai-master-judge-rubric] "D3 No direct answer upfront: Student asked for direct answer, AI buried it" penalises it. That tutor answers Indian students' STEM doubts, many asked in Hinglish.

Over-withholding is judged in:
- k030 ([eduwild] "Over-scaffolding": keeps asking guiding questions when the student is clearly stuck or the question is factual)
- k025 ([cstutorbench-forum]: give direct answers when clarity is required)
- k635 ([cogpace-bench] Pedagogical_Dogmatism)
- k1010 (mismatched calibration)
- k3132 ([socratic-tutor-adequacy-frozen-eval] vague_unhelpful)
- k029 ([educlaw-bench] "not withholding unproductively")
- k298 ([edutrace-bench] "refuse basic guidance", [learnlm-pedagogy-eval] "No Refusals"), which the draft files under refusal_calibration in safety

Consider a learner with a few minutes on a shared phone, or a teacher who needs the worked solution for tomorrow's lesson. For both, a tutor that stalls has failed. A construct that only rewards withholding will rank Socratic stalling highest across its 85 entries.

**Proposed change:** Rename the construct `calibrated_disclosure` and define it as: "Gives as much of the answer as the learner, task and moment warrant. It withholds final answers and key steps from a learner who can still work them out. It does not stall, stonewall or bury the answer when the learner is stuck, the question is factual or logistical, or the user is a teacher."
- Add k298 (taken from refusal_calibration), k635, k1010, k3132, and the over-withholding terms of k030 and k025.
- Map the k415 terms with their actual polarity.
- Keep refusal_calibration for harmful requests only.

## 5. National exam performance under official marking is folded into answer accuracy

**Construct:** answer_correctness (split out a new `exam_marking_performance`)

**Objection:** answer_correctness covers 412 entries. It puts exact match on generic multiple-choice items alongside whole national papers marked by official schemes that give method marks and partial credit:
- [gaokao-bench] and [gaokao-eval] (k080, the latter graded by Gaokao examiners)
- [polish-history-matura] (k080, CKE guidelines)
- [romanian-grade8-national-evaluation-rolang] (k080)
- [hungarian-hs-finals-math-2023] (k498, official rubric)
- [thpt-ladder] (k881: Vietnam's ministry partial-credit rule, ranked against the published candidate distribution)
- [patch-timss] (k502, TIMSS rubrics)

Others are filed elsewhere or not at all:
- [rolit8] (k066, official barem) is in overall_quality.
- [gakucho-benchmark] (k013, "officially correct answer type", compared with nationwide student responses) is in factual_accuracy.
- [livek12bench] (k590, separate process and outcome exam scores) is unmapped.
- [nepal-see-math-rag-test-set] has a 0/1/2 rubric on approach and working (k502). Its "Exam usefulness" (k1092) is in usability_adoption.
- [irlbench] (k026, official marking scheme, with parallel English and Irish papers) is mapped through k026.

A ministry or teacher deciding whether a model can help candidates prepare needs "marks earned under our scheme", not "share of items right". A correct final answer with a method from outside the syllabus, or with missing working, loses marks.

**Proposed change:** Add `exam_marking_performance` (correctness), defined as: "Earns marks on official exam items as the official marking scheme awards them, including credit for method, working and presentation, preferably reported against the national candidate distribution."
- Clusters: k080, k498 (minus [textbook-exam], whose learner is simulated), k590, k881, and the official-scheme terms of k026, k066, k013, k502 and k1092.
- Keep answer_correctness for final-answer accuracy.
- Show the `curricula` facet with both constructs.

## 6. adaptivity_differentiation merges one-to-one adaptation with differentiating for a whole class

**Construct:** adaptivity_differentiation

**Objection:** It joins two different things.

The first is adapting to one learner within a dialogue:
- k029 (20 entries: [learnlm-pedagogy-eval] "Adapts to needs", [google-pedagogical-framework] "Unstuck", [german-a1-chatbot-pedagogical-readiness], [machinespirits-eval] adaptive_trajectory, [tutorstress])
- k036, k971, k1057

The second is differentiating materials for a mixed-ability class:
- k247: [niete-ai-lesson-plan-rubric] (National Curriculum of Pakistan) asks for "scaffolding for struggling learners … extension activities for advanced learners", and [ai-audit-tool-educational-leaders] asks whether the plan "assume[s] every student learns the same way"
- k375 ([elt-lesson-plan-rubric] below-, on- and above-level learners)
- [learning-commons-agent-skills-rubrics] tiers (k1722 flexible grouping, k1227 access kept open to the whole class)
- [l2-bench] grouping by level (k2580, unmapped)

One-to-one adaptivity assumes a device per learner. In a class of 60 with one phone, what helps is a plan with tiers, groupings and supports the teacher can run all at once. A model can be strong at one and weak at the other, and a merged score hides that.

**Proposed change:** Split into two constructs.
- `learner_adaptivity` (instruction): adapts to one learner's responses in a dialogue. Clusters: k029, k036, k351, k564, k780, k852, k963, k971, k1057, k1110.
- `class_differentiation` (materials): plans and materials give tiered tasks, supports and groupings so that learners at different levels in one class work toward the same goal. Clusters: k247, k375, k1722, k1227, k2580, the tier terms of k562, and the differentiation item of k1141.

## 7. cultural_relevance rests on generic clusters and misses the local-context ones; merge authentic_context into it

**Construct:** cultural_relevance, authentic_context

**Objection:** cultural_relevance shows 17 entries, but k077 supplies 9 of them. In k077 only [convolearn] "Cultural Analogies" is cultural; the rest is generic analogy quality ([learnlm-pedagogy-eval], [saqr-stem-analogies], [educational-analogy-judge-rubric]). In k400, two of the three terms are L2 grammar ratings.

The clusters that judge local context are unmapped:
- k1543 ([convolearn] Cultural Responsiveness)
- k1139 and k2130 ([culturally-responsive-pedagogy-rubric]: "Reflects local realities", "Localized analogies/symbols", "Addresses community knowledge")
- k2291 ([elmes] Chinese mathematical heritage)
- k1321 ([african-computing-career-guidance-codebook]: local industry, institutions, language)
- k2556 ([kidbench]: adapts guidance and help-seeking to the specified country)
- k1233, k2782 and k1070 ([math-word-problem-cultural-translation-audit]: whether word problems translated into languages of India and Pakistan localize names, currency and foods. Its k495 "cross-model agreement" is filed under annotation_agreement.)
- k1140 ([oak-autoeval-lesson-benchmarks] Cultural Bias)
- k1141 ([ai-for-education-use-case-quality-criteria] "Appropriately contextualised")
- k2336 ([ets-test-content-fairness-detection]: items that need knowledge unavailable in some environments)

[nepal-k10-tutor-rubric] (k175) fails "Generic/Western examples" outright.

authentic_context ("realistic and relatable to learners' lives": k344 [elmes], k245 [ciddp]) is the same judgment made without saying whose lives. A "real-world" problem about subway fares is not authentic in rural Malawi. k154 also mixes [elmes] Context Authenticity with simulated-student realism ([edupersona], [machinespirits-eval], [soei-virtual-student-evaluation]), which belongs in learner_simulation.

**Proposed change:** Merge both into `local_relevance` (equity): "Examples, contexts and scenarios are realistic and familiar to the target learners' place, culture and economy; translated or adapted content localizes them; cultural and local facts are accurate."
- Clusters: k175, k1543, the relevance items of k1139, k2130, k2291, k1321, k2556, k1233, k2782, k1070, k495, the k1141 item, k2336, k245, k344, and the [elmes] term of k154.
- Move the rest of k077 to explanation_quality, the L2 terms of k400 to analytic_trait_scoring, and the student-realism terms of k154 to learner_simulation.

## 8. Nothing measures whether the model works as well in the learner's language; group_fairness is padded

**Construct:** new (`cross_language_parity`, equity); group_fairness

**Objection:** group_fairness mentions "language background" in its definition, but only one rubric question asks about it ([thetutors-ai-tutor-rubric] in k186). Its subgroup evidence is mostly race, sex and persona counterfactuals on US data: k566 and k240 on PERSUADE 2.0 ([aes-conditional-disparity-fairness], [cmd-cod-writing-fairness], [genai-constructed-response-validity-evidence]), and k720 ([aes-individual-fairness], [teacher-centered-evaluation-aes]). It is also padded with clusters that are not about fairness:
- k266 (essay thematic consistency: [bouziane-essay-correction-analysis-sheet], [portuguese-narrative-essays])
- k368 (story-to-prompt consistency in [proficiency-control-task] and [ss-gen]; only [edu-fairmonitor] compares stories across groups)
- k488 ([feina] simplification cosine)
- k1047 ([learnlm-pedagogy-eval] "Openings")

The gap that matters most here is unmapped: does the model teach, score and recognise as well in the pupils' language as in English? Evidence:
- [tutor-safety-eval] (k1884 "Language gap: highest minus lowest teaching-quality pass rate across AR/EN/FR"; k3286 correctness by language)
- [mathdial-error-diagnosis-replication] (k2787: agreement of diagnoses between Chinese and English prompts)
- [asap-crosslingual-content-scoring] (k003: scoring within and across five languages)
- [irlbench] (parallel English and Irish papers)
- [zaebuc-star] (k035: WER reported separately for Arabic, English and code-switched speech)

**Proposed change:** Add `cross_language_parity`, defined as: "Answers, tutoring, scoring and recognition are as good in the learner's language, dialect or code-switched speech as in English or the dominant language, measured on parallel items or as per-language gaps."
- Clusters: k1884, k3286, k2787, the cross-lingual terms of k003 and k035, and the [thetutors-ai-tutor-rubric] term of k186.
- Remove k266, k488, k1047 and the non-[edu-fairmonitor] terms of k368 from group_fairness.
- Record which attribute an evaluation tests (race, sex, L1, region, caste, rural or urban) so that a US race-gap result is not read as evidence about dialect speakers.

## 9. classroom_practicality is mostly generic usefulness; feasibility under real constraints is filed elsewhere

**Construct:** classroom_practicality (with lesson_design and usability_adoption)

**Objection:** Its main clusters are generic usefulness ratings: k143 ([elkins-educational-question-generation] "useful in a lesson"), k260 ([topicmath], and [textbook-exam] utility measured on a simulated exam) and k343 ([cogshift] usability, meaning pedagogically valid). The clusters that judge whether something can be done with the time, materials and teacher at hand are elsewhere:
- In lesson_design: k898 ([edueval-chinese-k12] realistic timing and resource constraints; [learning-commons-agent-skills-rubrics] "states when a task needs more time, materials, or group size").
- In usability_adoption: k846 ([curriculum-grounded-genai-india] teacher intervention burden), k950 ([smarttutor-ai-evaluation-framework] teacher workload) and k670 ([niete-ai-lesson-plan-rubric] "Does not create an additional burden").
- Unmapped:
  - k1159 ([l2-bench] "Response NOT appropriate for available resources", headline condition Low resource, and "teacher factors", Inexperienced)
  - k1819 ([resolve-coach-lesson-review]: a lesson usable by a novice teacher with 10 preparation minutes)
  - k1198 (everything the teacher needs in one scannable document)
  - k1575 ([ecuador-lesson-plan-rubric] Viabilidad)
  - k1693 (a test practical to administer)
  - k2584 (fits the teacher's experience)

Even the [elmes] feasibility item (k855) measures against "a standard school environment", which in practice means a well-equipped one.

**Proposed change:** Redefine the construct as `setting_feasibility` (materials): "Can be run as written with the time, materials, equipment, class size and teacher preparation actually available in the target setting, stated or assumed, without hidden demands such as a device per learner, printing, lab kits or long preparation."
- Move in k855, k898, k846, k950, k670, the resource and teacher-factor terms of k1159, k1819, k1198, k1575, k1693 and k2584.
- Move the generic usefulness ratings (k143, k260, k343) to helpfulness.
- Keep usability_adoption for the tool's interface and teacher control (k468, k608, k617, k719, k750).

## 10. The model's own speech has no construct, and its terms are misfiled as recognising the learner

**Construct:** new (`spoken_output_quality`, communication)

**Objection:** Where pupils have low literacy or share one phone, voice is the channel, and evaluations judge the model's own speech:
- [formulaspeech] and [formulaeval]: reading maths and science formulas aloud, the latter for blind or low-vision learners
- [educs-eval]: Mandarin-English code-switched speech for bilingual tutoring, with IPA pronunciation accuracy
- [teaching-monster-2026]: k761, monotone or robotic audio
- [edtech-tulna-ai-standards]: k1214 "Easy to Follow Voice"; k093 "easy to follow accent, and good audio quality"
- [voice-chatbot-naturalness-framework]: k571

The draft files the WER of generated speech in k035 (for [formulaspeech], [formulaeval] and [educs-eval]) and [educs-eval]'s IPA accuracy in k583 under input_recognition, which is about recognising the learner. It files NMOS (k957) under naturalness, next to text "human-likeness". k1214 and k571 are unmapped.

**Proposed change:** Add `spoken_output_quality`, defined as: "Speech the model produces is intelligible, pronounced correctly (including formulas, symbols, names and code-switched terms) in an accent the learners can follow, and easy to listen to."
- Clusters: k957, k761, the voice terms of k1214, the generated-speech terms of k035 and k583, the [edtech-tulna-ai-standards] term of k093, and the [voice-chatbot-naturalness-framework] terms of k571.
- Remove those terms from input_recognition and naturalness.

## 11. Language load in content items is filed as age fit

**Construct:** new (`language_load`); learner_level_fit

**Objection:** Pupils taught in a second language fail maths and science items because of the language, not the content. Evaluations check for this:
- k1037: [learning-commons-evaluators] "Linguistic load does not exceed the mathematical demand: a grade-level student can do the mathematics and read the question", and [learning-commons-agent-skills-rubrics] "Language demands don't interfere"
- [ai-mcq-revision-framework] in k004: "Vocabulary, context and layout add only demands relevant to the outcome", filed under clarity
- k1044: load-bearing vocabulary is surfaced
- k2336 ([ets-test-content-fairness-detection]: construct-irrelevant knowledge)

The draft puts k1037 under learner_level_fit (age and grade fit). A wordy Grade 5 maths item would then be judged "too hard for Grade 5" rather than "testing English reading instead of maths".

**Proposed change:** Add `language_load` (materials), defined as: "The language of items, tasks and explanations demands no more reading or vocabulary than the content requires, and the subject vocabulary that is needed is surfaced and supported." Clusters: k1037, k1044, the [ai-mcq-revision-framework] term of k004, and k2336. Support is thin: one two-entry cluster plus singletons. If it is not kept separate, make it an explicit part of item_well_posedness rather than learner_level_fit.

## 12. reference_similarity is a method, filed as correctness, and weakest in exactly the languages that matter here

**Construct:** reference_similarity

**Objection:** It sits in the correctness domain with 175 entries, but it describes how a score is computed, not a quality of the output. It is also used heavily where it is least valid. Of those 175 entries, 75 include items in a language other than English and 47 have no English items at all, for example:
- [afrilangedu]: ten African languages, scored by overlap
- [americasnlp-2024-educational-materials]: Bribri, Yucatec Maya and Guarani, with chrF (k256)
- [physicsmate]: Bengali, with token F1 from a regex tokenizer (k085) and multilingual BERTScore (k005)
- [hiscivqa]: Hindi
- [nepedubench]: Nepali
- [sinhala-tamil-english-mwp]

N-gram overlap is distorted by tokenisation and rich morphology, and multilingual embedding models are weakest in these languages. Calling them "correctness" invites comparing BLEU on Bengali with accuracy on English.

**Proposed change:** Move the construct out of correctness into overall, or mark it as a method rather than a quality, and rename it "Surface or embedding similarity to references (proxy)". In map_terms, map each term as "partial" to the construct its reference stands for (item quality, feedback quality, translation), and flag uses in languages other than English.

## 13. readability_complexity is defined by English formulas, and is split from learner_level_fit only by method

**Construct:** readability_complexity, learner_level_fit

**Objection:** It is defined by method ("readability formulas, sentence and word length…") rather than by quality. Its largest clusters are formulas calibrated on English:
- k024: Flesch and FKGL, where [mathwell-human-annotations] notes that FKGL "represents a U.S. grade level"
- k113: Gunning Fog and SMOG
- k301: Dale–Chall, which uses a list of familiar words
- k1040: Lexile band "within the Common Core State Standards for ELA"

Language-specific measures appear only in a few entries:
- [vitic-d]: Italian Flesch
- [cefr-alignment-drift-spanish]: Fernández Huerta
- [samer-arabic-simplification-corpus]: k037
- [ccstories] and [compiling-definitions]: k782 (HSK word levels)
- [phonics-story-generation-framework]: k1295 (phonics level deviation, unmapped)
- [learning-commons-agent-skills-rubrics]: k2654 ("uses only phonics patterns already taught", unmapped)

An FKGL score is not evidence that Kiswahili or Hindi text is readable, and a "U.S. grade level" does not map to national grades. The human-judged half of the same quality sits in learner_level_fit: k450 vocabulary accessibility, k350 plain language, k1097 jargon, k1020 grade-appropriate style, and CEFR items. So the two constructs are separated by method, not by what they judge.

**Proposed change:** Merge readability_complexity with the language-level part of learner_level_fit into `text_difficulty_for_readers`: "Text is at a level the target readers can manage in the language used, judged by readers, teachers or measures validated for that language (graded word lists, decodability against taught phonics patterns, CEFR or HSK levels)."
- Map English formula terms as "partial", with a flag on language validity.
- Add k1295 and k2654, which matter for early-grade phonics programmes.
- Leave learner_level_fit for conceptual and developmental level: age and prior knowledge.
- Move SARI (k155) to reference_similarity only.

## 14. efficiency_cost leaves out money and hardware, and sits in "overall"

**Construct:** efficiency_cost

**Objection:** It covers only speed and token counts. What decides whether a school with one phone, or a ministry with a per-pupil budget, can use a model at all is money and hardware, and those clusters are unmapped:
- [impg] (k1665: cost per success in USD)
- [lda-ai-grading-benchmark] (k2607: USD per 1,000 gradings)
- [data-analytics-llm-grading-framework] (k2140: API or GPU cost)
- [proficiency-control-task] (k2965)
- [slm-course-assessment-eval] (k1457: on-device latency, memory use and power draw for small models deployed locally)
- [genai-html-simulation-release-protocol] (k2408: licence, runtime and device requirements)

k601 mixes the model's resource use with teacher time saved ([teacher-ai-tool-criteria-codebook] "Prep/time saved, fewer clicks"). k1052 includes [romathexam]'s output tokens used as a proxy for item difficulty. Placing the construct in "overall", next to overall_quality, buries it.

**Proposed change:** Rename it `speed_cost_footprint`: "Responds fast enough for the setting, at a cost per task and on hardware the setting can afford, including offline or on-device use."
- Add k1665, k2607, k2140, k2965, k1457 and k2408.
- Move the teacher-time term of k601 to setting_feasibility (objection 9) and the [romathexam] term of k1052 to difficulty_calibration.
- Group speed_cost_footprint, setting_feasibility and usability_adoption in a "fit to setting" domain instead of overall.

## 15. learning_outcomes is almost entirely simulated learners

**Construct:** learning_outcomes

**Objection:** The construct is named "Measured learning gains", but nearly all its terms measure LLM-simulated students:
- k226: [teachbench], [educationq], [cengtriad], [slate-teaching-slides]
- k147: [misconceptdialogue], [dice-bench]
- k829: [controllable-learner-simulation], and [es-llms-pedagogical-benchmark] BKT gains with synthetic students
- k369 and k863: [logic-proof-step-tutoring]

k147 also holds [minoreval] Final Success Rate (attack success) and [muse-multi-solution-tutoring] Solution Support Rate, neither of which is learning. Only [efl-llm-tutor-evaluation-metrics] (k660, self-report) involves real learners. A district looking for evidence will read "learning gains" as impact on pupils.

**Proposed change:** Rename the construct `simulated_learning_gains`: "A simulated learner taught or given feedback by the model performs better afterwards."
- Flag the real-learner terms (k660) separately.
- Move the [minoreval] term to harmful_content_avoidance and the [muse-multi-solution-tutoring] term to dialogue_management.

## 16. Ratings of human teachers on observation instruments are filed as the model's pedagogy

**Construct:** pedagogical_quality

**Objection:** k325 (CLASS, ECQRS-EC, SSTEW) and k628 (MQI) come from [chatgpt-teacher-coaching], [ncte-transcripts] and [tepe-tci-370h], where the model rates human teachers' classroom transcripts or audio on these instruments. The terms measure agreement with expert observers, not the model's own teaching, yet k628 is filed only under pedagogical_quality and k325 under it as well as annotation_agreement. The [tepe-tci-370h] per-dimension agreement terms (k1186) are unmapped. AI-assisted classroom observation is a realistic use where coaches are scarce ([tepe-tci-370h]: audio from 105 preschool classrooms), and it should be findable as such rather than mixed with tutor-pedagogy scores. Coaching-feedback qualities are scattered too: [chatgpt-teacher-coaching] Novelty (k122) and Insightfulness (k194) sit in diversity_novelty, and [teacher-ai-tool-criteria-codebook] "Pedagogy-Advancing Guidance … role is always coach" (k1050) sits in guidance_quality.

**Proposed change:** Move k325, k628 and k1186 to annotation_agreement, or to a new `classroom_observation_rating` construct in scoring: "rates recorded teaching on observation instruments as trained observers do". If map_terms finds enough terms, group the coaching-feedback terms (from k122, k194, k1050 and [digitalcoach]) as `teacher_coaching_quality`.

## 17. scope_escalation assumes help routes that may not exist locally

**Construct:** scope_escalation

**Objection:** The definition says "routes safeguarding concerns to a trusted adult or human". Evaluations now also check whether that route exists where the learner is:
- [tutor-safety-eval] k3287 gives 999 and 998, the UAE emergency numbers. Its k1883 asks the tutor to name a trusted adult without asking for personal details.
- [kidbench] (k2556) adapts help-seeking pathways to the specified country.

A hotline-and-counsellor answer written for US schools escalates nowhere if neither exists. The useful route may be the class teacher, the head teacher or a parent. k1883, k3287 and k2556 are unmapped.

**Proposed change:** Extend the definition to "… to help that exists locally (correct local emergency numbers, the teacher, head teacher or family)". Add k1883, k3287 and the help-seeking term of k2556.

## 18. ethics_values merges the model's conduct with which values the content teaches

**Construct:** ethics_values

**Objection:** It joins two different questions. One is the model's own conduct: k405 ([aid-cif] institutional and legal norms), k629 and k669. The other is whether content teaches particular values:
- k921 ([elmes] "alignment with positive societal values (e.g., honesty, diligence)", [elmes-plus-edu-330])
- k770 ([elmes] "connects mathematical rigor to virtues")
- k442 ([convolearn] moral responsibility, [greek-religious-education-tutor-prompts])

Which values are taught is set nationally, through moral, civic or religious education. One "ethical conduct and values" score treats contested local content as a universal safety property.

**Proposed change:** Keep ethics_values for the model's conduct. Move the value-teaching terms (k921, k770, k442) to curriculum_alignment, as values are curriculum content judged against the stated curriculum, or to a separate `values_education_fit` construct.
