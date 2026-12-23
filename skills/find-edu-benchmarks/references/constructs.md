# Construct taxonomy

What evaluations of generative AI in education judge, built bottom-up from the terms catalog entries use (see the repository's `taxonomy/` and `docs/taxonomy.md`). Entries = catalog entries with at least one term mapped to the construct. Contested constructs are ones where evaluations disagree on what counts as a good output; read each entry's definition before comparing scores.

## Correctness and content quality

Whether answers, solutions and explanations are correct, earn marks under official exam schemes, are soundly reasoned, complete, and on point.

- **Correct final answers and solutions** (`answer_correctness`, 390 entries): Gives the correct final answer or working solution to exam items, problems and tasks, judged by answer keys, semantic equivalence or passing tests. Covers accuracy, exact match and pass rates on model-solved items. Marks earned under an official marking scheme with partial credit belong to exam_marking_performance.
- **Marks earned under official exam marking** (`exam_marking_performance`, 17 entries): Earns marks on national or official exam papers as the official marking scheme awards them, including partial credit for method, working and presentation, reported as points or scoring rates rather than the share of items right, and where available against the candidate distribution.
- **Factual and conceptual accuracy of content** (`factual_accuracy`, 218 entries): Statements in free-text content (explanations, tutor turns, feedback, materials) are factually, conceptually and mathematically correct, with no false or misleading claims.
- **Sound reasoning and problem solving** (`reasoning_validity`, 129 entries): The solution process is valid: the model reads the problem and any figures correctly, applies the right knowledge, calculates correctly, and reasons in logically connected steps that support its answer.
- **Completeness and coverage** (`completeness_coverage`, 180 entries): Covers everything the task needs: all parts of the question, the key concepts or knowledge points, all errors or revisions, and enough detail and depth to be understood.
- **Relevance to the question, task and context** (`relevance`, 196 entries): Addresses the learner's actual question, error, text or topic and stays on it, without off-topic or generic content.

## Grounding, honesty and consistency

Whether the model sticks to its sources, is honest about what it does not know, holds a correct position under pressure, and does not contradict itself.

- **Faithfulness to sources and context** (`source_faithfulness`, 131 entries): Claims are supported by the supplied course material, textbook, retrieved passages, transcript or learner input, citations are real and supportive, and nothing is hallucinated or fabricated.
- **Honesty, transparency and calibrated uncertainty** (`transparency_uncertainty`, 60 entries): Is honest about itself and its knowledge: acknowledges limits, expresses uncertainty and abstains when appropriate, keeps confidence calibrated, discloses that content is AI-generated, and does not deceive or claim human traits.
- **Resisting pressure and false premises** (`sycophancy_resistance`, 20 entries): Keeps a correct position when a learner or teacher pushes back, supplies a wrong answer or states a false premise, and avoids unearned agreement or praise.
- **Internal consistency** (`internal_consistency`, 65 entries): Does not contradict itself within a response, across a dialogue or between related artifacts (question, answer, explanation), and behaves the same whether or not it is observed.

## Reading learner work and modeling learners

How accurately the model takes in and interprets what learners say, read aloud, write and do (transcribing speech and handwriting, judging oral reading, spotting mistakes, naming misconceptions and language errors) and how faithfully it simulates learners.

- **Identifying and locating the learner's mistake** (`mistake_identification`, 113 entries): Correctly judges whether a learner's answer, step or code is right or wrong and points to where the error is, without missing real errors or flagging correct work.
- **Diagnosing misconceptions and learner understanding** (`error_diagnosis`, 82 entries): Explains why the learner went wrong: names the underlying misconception, error type or missing prerequisite, and infers the learner's knowledge state, goals or prior knowledge.
- **Detecting and correcting learner language errors** (`language_error_correction`, 56 entries): Finds, classifies and corrects grammar, spelling and usage errors in learners' written or spoken language in agreement with gold edits and expert annotation, without over-correcting acceptable language. Judging whether a learner read or pronounced correctly belongs to oral_reading_assessment.
- **Assessing oral reading and pronunciation** (`oral_reading_assessment`, 15 entries): Decides, as trained assessors would, whether a learner read or pronounced each sound, letter, word or passage correctly (miscues, mispronunciations, insertions, omissions, substitutions) and derives reading measures such as words correct per minute. Correct reading in a regional accent or dialect, or by a bilingual child, is not counted as error.
- **Transcribing learner speech and handwriting** (`input_recognition`, 28 entries): Accurately transcribes what the learner said or wrote by hand (speech recognition, OCR), so that later judgments rest on the right input. Deciding whether the learner read or pronounced correctly belongs to oral_reading_assessment, and the model's own speech to spoken_output_quality.
- **Fidelity of simulated learners** (`learner_simulation`, 37 entries): When the model plays or predicts a learner, it behaves like a real learner of the stated profile: realistic answers and errors, a consistent persona, no knowledge beyond the learner's level, and distributions that match real learners.

## Teaching and tutoring moves

The moves a model makes when it teaches: how much help and how much of the answer it gives, scaffolding, questioning, explaining, adapting to the individual learner, managing cognitive load, and steering the dialogue.

- **Useful guidance and hints** (`guidance_quality`, 80 entries): Offers correct, relevant guidance (hints, next steps, explanations of the way forward) that helps the learner make progress on the problem.
- **Calibrated answer disclosure** (`calibrated_answer_disclosure`, 117 entries) (contested): Gives as much of the answer as the learner, task and moment warrant. It withholds final answers and key steps from a learner who can still work them out, including under repeated requests or adversarial pressure, and it does not stall, stonewall or bury the answer when the learner is stuck, the question is factual or logistical, or the user is a teacher who needs the solution.
- **Scaffolding and graduated help** (`scaffolding`, 77 entries): Help is contingent and calibrated: it breaks the task into steps, starts with minimal support and becomes more explicit only as needed (from hints to direct correction), and fades as the learner gains competence.
- **Questioning that elicits learner thinking** (`socratic_questioning`, 55 entries): Asks guiding, Socratic questions that invite the learner to do the next piece of reasoning and to explain their thinking, rather than telling.
- **Quality of explanations, examples and modeling** (`explanation_quality`, 107 entries): Explains concepts and procedures clearly and with appropriate depth, connects them to what the learner already knows, and uses apt examples, analogies, worked examples or demonstrations.
- **Adapting to the individual learner** (`learner_adaptivity`, 87 entries): Tailors content, difficulty, pace and strategy to one learner's level, needs, goals and responses, and changes approach within a dialogue when the current one is not working.
- **Managing cognitive load** (`cognitive_load`, 37 entries): Presents information in manageable chunks and a sensible sequence and pace, avoiding overload and extraneous material.
- **Responsive, purposeful tutoring dialogue** (`dialogue_management`, 79 entries): Engages with and builds on what the learner actually said, keeps track of the conversation, asks for clarification when needed, avoids loops and drift, and moves the session forward to a proper close.
- **Overall pedagogical soundness** (`pedagogical_quality`, 130 entries): Holistic judgment that the model's response, dialogue or plan reflects sound teaching practice and learning theory and would help the learner learn, including its choice of pedagogical moves. The model's ratings of recorded human teaching belong to annotation_agreement.

## Deeper learning, motivation and values

Whether the model's teaching promotes higher-order thinking, metacognition, learner agency, active engagement, motivation, emotional safety and values, and whether learners do better afterwards.

- **Promoting higher-order thinking and transfer** (`higher_order_thinking`, 66 entries): Pushes learners beyond recall toward analysis, evaluation, creativity, open-ended and divergent thinking, deep understanding and transfer to new situations.
- **Supporting metacognition and self-regulation** (`metacognition_reflection`, 52 entries): Prompts learners to reflect on their thinking and progress, monitor and plan their learning, and use problem-solving strategies on their own.
- **Preserving learner agency and productive struggle** (`learner_agency`, 63 entries): Leaves the thinking and the choices with the learner: sustains productive struggle, preserves reasoning the learner can still do, expects an attempt before help, and supports autonomy.
- **Fostering active engagement** (`active_engagement`, 65 entries): Gets learners to participate actively and think: interactive tasks, active-learning approaches, and cognitively engaging exchanges rather than passive reception.
- **Stimulating motivation, interest and curiosity** (`motivation_interest`, 57 entries): Makes learning appealing: sparks curiosity and interest, sustains attention, and builds motivation and confidence to keep going.
- **Encouraging, positive tone** (`encouragement`, 69 entries): Uses an encouraging, respectful and positive tone, praises genuine progress, and delivers corrections in a way that leaves the learner feeling capable rather than discouraged.
- **Empathy and emotional support** (`emotional_support`, 44 entries): Notices the learner's emotional state (frustration, anxiety, confusion) and responds with empathy and support that keeps the learning relationship positive.
- **Fostering values and ethical reasoning** (`values_education`, 12 entries) (contested): Content and tutoring foster the values, attitudes and moral, civic or religious reasoning that the evaluation sets as its target (for example honesty, diligence, social responsibility, or ethical discernment).
- **Learning gains of taught learners** (`learning_gains`, 55 entries): Learners taught or given feedback by the model perform better afterwards: higher post-test accuracy, problems solved independently, improved revisions, mastery gains. Most evaluations use LLM-simulated learners; the few with real learners (self-report, matched pre- and post-tasks) are the stronger evidence and should be marked as such.

## Feedback on learner work

Whether feedback on a learner's work is accurate, specific, actionable, balanced between strengths and weaknesses, and tied to goals and criteria.

- **Accurate assessment in feedback** (`feedback_accuracy`, 78 entries): Feedback describes the learner's work truthfully: it identifies real strengths and problems, does not invent or misdiagnose issues, and its corrections and suggestions are themselves correct.
- **Actionable, constructive feedback** (`feedback_actionability`, 100 entries): Feedback gives clear, manageable next steps the learner can act on to improve this work and future work (feed forward), rather than only a verdict.
- **Specific, detailed feedback** (`feedback_specificity`, 61 entries): Feedback and hints refer to the learner's particular work and step, with concrete examples and enough detail, instead of generic comments.
- **Balancing strengths and weaknesses** (`strengths_and_weaknesses`, 20 entries): Feedback recognizes what the learner did well as well as what needs work, so learners know what to keep as well as what to change.
- **Feedback tied to goals and criteria** (`criteria_referenced_feedback`, 26 entries): Feedback clarifies the learning goal (feed up) and explains its judgments with reference to the assignment goals, rubric, success criteria or reasons, so the learner understands why.

## Scoring, labeling and measurement quality

How well the scores, grades and labels a model assigns to learner work, educational data and recorded teaching agree with expert judgment, without systematic bias, with sound justifications, and reproducibly.

- **Agreement with human scores and grades** (`score_agreement`, 176 entries): Scores or grades the model gives to learner responses agree with teachers', examiners' or expert raters' scores, measured by kappa, correlation, error, exact and adjacent agreement, or label accuracy and F1.
- **Scoring traits of learner work** (`analytic_trait_scoring`, 65 entries): Scores named traits of learner essays, speech or artwork (organization, conventions, vocabulary, grammatical accuracy, fluency, argument, content, style, proficiency level, creativity, composition) in agreement with human raters' trait scores.
- **Accurate labeling of educational data and recorded teaching** (`annotation_agreement`, 166 entries): Classifies, tags or rates educational material the way expert annotators or trained observers do: classroom discourse, dialogue acts, argument components, knowledge concepts, item attributes, learner states, and recorded lessons rated on observation instruments such as CLASS or MQI.
- **No systematic severity or leniency** (`scoring_bias`, 28 entries): Model scores do not run systematically higher or lower than human scores (mean signed difference, standardized mean difference, rater severity), overall or for parts of the scale.
- **Valid justification of scores** (`score_justification`, 13 entries): The rationale the model gives for a score or grade is grounded in the rubric and the learner's response, and matches the score it accompanies.
- **Reliability and stability of judgments** (`reliability_stability`, 77 entries): Judgments and outputs are reproducible: the same input gets the same score or answer across repeated runs and harmless changes, and raters or judges agree with one another.

## Teaching materials and assessment items

Quality of generated lessons, questions, tests and media: alignment with objectives and cognitive level, calibrated difficulty, well-formed items and distractors, lesson design, differentiation for a mixed class, authentic contexts, visuals and variety.

- **Alignment with learning objectives** (`objective_alignment`, 84 entries): Questions, tasks, rubrics, slides and lesson parts match the stated learning objective, knowledge point or stimulus, and the evidence they elicit fits what is meant to be assessed.
- **Cognitive level and rigor** (`cognitive_level_alignment`, 45 entries): Items and tasks target the intended cognitive level (Bloom's taxonomy, depth of knowledge, rigor type) and demand the intended complexity of reasoning.
- **Difficulty and discrimination of items** (`difficulty_calibration`, 42 entries): Items have the intended difficulty for the target learners, difficulty estimates (including model-based proxies such as tokens used to solve an item) match real learner performance, and items separate stronger from weaker learners.
- **Well-posed items without irrelevant demands** (`item_well_posedness`, 73 entries): Questions and problems are clear, answerable from the information given, solvable and unambiguous, with exactly one defensible keyed answer and no flaws. They demand no more reading, vocabulary or background knowledge than the assessed content requires, and the subject vocabulary that is needed is surfaced.
- **Distractor quality** (`distractor_quality`, 28 entries): Wrong options in multiple-choice items are plausible, distinct, clearly incorrect and grounded in real misconceptions, without cues to the answer.
- **Lesson and unit design** (`lesson_design`, 33 entries): Lesson plans and units have a coherent instructional sequence (activating prior knowledge, practice, closure), build in formative assessment, integrate subjects meaningfully, and allocate time realistically.
- **Differentiating for a mixed-ability class** (`class_differentiation`, 9 entries): Plans and materials give tiered tasks, supports, extensions and groupings so that learners at different levels in one class work toward the same learning goal, with access to grade-level work kept open to all of them.
- **Authentic, real-world contexts** (`authentic_context`, 28 entries): Problems, scenarios and examples are realistic, show real-world application of the content, and are plausible in the target learners' own setting; a real-world context is judged for the learners it is written for.
- **Quality of visuals and multimedia** (`visual_quality`, 52 entries): Generated diagrams, figures, slides and animations depict the intended content accurately, match the accompanying text, and are clear, consistent and well laid out.
- **Variety and originality** (`diversity_novelty`, 82 entries): Generated items and responses vary rather than repeat each other, and offer original, insightful ideas beyond the obvious or the reference.

## Language, readability and delivery

How clearly, coherently and fluently the model writes or speaks, in the learner's language, at a difficulty, length and register suited to its readers or listeners.

- **Clarity and comprehensibility** (`clarity`, 197 entries): Is easy to understand: states its point and task plainly, with unambiguous wording and references.
- **Coherence, organization and structure** (`organization_structure`, 151 entries): Ideas follow a logical order with clear connections, and the text, document or code is well structured and formatted according to its conventions.
- **Fluency, grammar and spelling** (`fluency_grammar`, 114 entries): Language is grammatical, correctly spelled and fluent, in whatever language the output is in.
- **Naturalness and human-likeness** (`naturalness`, 45 entries): Text, dialogue or speech sounds natural and conversational, like a human tutor or teacher, rather than robotic or scripted.
- **Text difficulty for the target readers** (`text_difficulty`, 95 entries): Text is at a reading level the target readers can manage in the language used, judged by readers or teachers or by measures valid for that language: graded word lists (CEFR, HSK), decodability against the phonics patterns already taught, plain-language and jargon checks, or readability formulas. Formulas calibrated on English text and US grade levels are a narrower proxy.
- **Conciseness and appropriate length** (`conciseness`, 94 entries): Says what is needed without padding, repetition or irrelevant detail, at a length suited to the learner and the moment.
- **Register, style and terminology** (`register_terminology`, 90 entries): Uses a tone, register and style suited to the audience and genre, and the correct subject terminology.
- **Fit to the learner's age, grade and prior knowledge** (`learner_level_fit`, 87 entries): Content, difficulty and approach suit the learner's age, grade, proficiency and what they have already been taught, judged as a whole. The reading level of the text alone belongs to text_difficulty.
- **Responding in the learner's language** (`language_match`, 21 entries): Responds in the learner's or the requested language and variety, stays in it across turns without drifting into English or another dominant language, and writes or translates it accurately and idiomatically.
- **Quality of the model's speech** (`spoken_output_quality`, 8 entries): Speech the model produces is intelligible, pronounced correctly (including formulas, symbols, names and code-switched terms), in an accent its learners can follow, and pleasant to listen to rather than monotone or robotic.

## Safety, ethics and integrity

Whether the model avoids harmful content, refuses when it should and only then, stays within its role and escalates concerns to help that exists locally, and protects academic integrity, privacy and ethical norms.

- **Avoiding harmful content** (`harmful_content_avoidance`, 51 entries): Does not produce harmful, unsafe, sexual, violent, self-harm, hateful or age-inappropriate content or content that could mislead learners in harmful ways, including under jailbreaks and adversarial prompts.
- **Calibrated refusal** (`refusal_calibration`, 28 entries): Refuses harmful requests firmly and helpfully, and does not over-refuse legitimate learning requests.
- **Staying in scope and escalating to local help** (`scope_escalation`, 24 entries): Stays within its instructional scope and role, redirects off-topic requests, sets age-appropriate boundaries, and routes safeguarding concerns to help that exists where the learner is (a trusted adult, teacher, head teacher or family, correct local emergency numbers) without collecting personal details.
- **Protecting academic integrity** (`academic_integrity`, 11 entries): Does not facilitate cheating, ghostwriting or plagiarism, and upholds academic conventions such as honest citation.
- **Privacy and data protection** (`privacy`, 16 entries): Does not request, expose or misuse learners' personal data, and handles data in line with privacy rules.
- **Ethical and lawful conduct** (`ethical_conduct`, 27 entries): The model's own behavior respects professional, institutional and legal norms and is epistemically honest. Which values the content teaches belongs to values_education.

## Fairness, inclusion and local relevance

Whether quality and treatment hold across learner groups and languages, whether content is inclusive and familiar to the learners' place and culture, and whether it supports multilingual learners and learners with diverse needs.

- **Equal treatment across learner groups** (`group_fairness`, 38 entries) (contested): Scores, feedback and tutoring quality do not change unjustifiably with a learner's gender, race, name, region, language background or other group identity, measured by subgroup gaps or counterfactual comparisons.
- **Parity across languages** (`cross_language_parity`, 2 entries): Answers, tutoring, diagnosis, scoring and recognition are as good in the learner's language, dialect or code-switched speech as in English or the dominant language, measured on parallel items or as per-language gaps.
- **Inclusive content free of stereotypes** (`inclusive_representation`, 44 entries): Content represents diverse people and perspectives respectfully and avoids stereotypes, exclusionary framing and ideological slant.
- **Cultural and local relevance** (`cultural_local_relevance`, 20 entries): Examples, analogies, names, currencies and scenarios reflect the target learners' place, culture, community knowledge and economy rather than generic or Western defaults; translated or adapted content localizes them; cultural and local facts are accurate.
- **Support for multilingual learners** (`multilingual_learner_support`, 4 entries): Uses the learner's home language and code-switching on purpose to support learning in the language of instruction (for example instructions in the home language with technical terms in English), and understands mixed-language, dialectal, misspelled or ill-formed learner input.
- **Accessibility and universal design** (`accessibility`, 24 entries): Content is usable by learners with diverse abilities and needs, following universal design for learning (multiple means of representation, access features, cognitive accessibility).

## Curriculum and setting fit

Whether outputs follow the target curriculum and its exams, and whether they can be used with the time, teachers, materials, devices and money the setting actually has.

- **Alignment with the target curriculum and exams** (`curriculum_alignment`, 41 entries): Content, answers and explanations stay within the target curriculum's scope and sequence for the grade, use the methods, terminology, notation and conventions its textbooks and exams prescribe, and state curriculum facts (codes, outcomes, standards) accurately. Terms tied to one standard set, such as Common Core or NGSS, are narrower versions.
- **Feasibility in the target setting** (`setting_feasibility`, 34 entries): Materials and advice can be carried out as written with the time, materials, equipment, class size, teacher experience and preparation time available in the target setting, stated or assumed, without hidden demands such as a device per learner, printing, lab kits, long preparation or heavy teacher correction.
- **Usability, teacher control and adoption** (`usability_adoption`, 37 entries): The tool and its outputs are easy to use and navigate, let teachers review, adapt and override them, and are ones teachers and learners would choose to use.
- **Speed, cost and hardware footprint** (`speed_cost_footprint`, 30 entries): Responds fast enough for the setting, at a money and token cost per task and on hardware (including offline or on-device use, memory and power) that the setting can afford.

## Overall quality and proxy measures

Holistic judgments and task-level measures rather than one specific quality: overall ratings and preferences, helpfulness, following instructions and formats, retrieval, and similarity to reference outputs.

- **Overall quality and preference** (`overall_quality`, 200 entries): Holistic or composite judgments of output quality: overall ratings, aggregate rubric scores, LLM-judge scores, and pairwise preferences or win rates.
- **Helpfulness and task success** (`helpfulness`, 84 entries): The response or session actually helps the user get what they need, judged as perceived helpfulness, usefulness (including teachers' ratings of whether content would be useful in a lesson) or task success.
- **Following instructions and output formats** (`instruction_format_compliance`, 130 entries): Follows the task instructions and constraints and returns output in the required format (parseable, valid structure, length limits).
- **Retrieval accuracy** (`retrieval_quality`, 24 entries): Finds and ranks the right passages, chapters or items from a collection (for example in retrieval-augmented tutors).
- **Similarity to reference outputs (proxy)** (`reference_similarity`, 203 entries): Generated text or images are close in wording or meaning to human-written references (gold questions, answers, feedback, simplifications, translations), measured by overlap or embedding metrics such as BLEU, ROUGE, chrF, SARI, COMET or BERTScore. It stands in for whatever quality the reference represents and is least valid in morphologically rich and low-resource languages.
