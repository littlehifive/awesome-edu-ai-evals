# Extraction instructions (pass 1)

These are the instructions given to each Claude extraction agent. Each agent gets one batch file,
`search/work/rounds/rN/bXXX.jsonl`, with one candidate per line. A candidate groups screened-in
records that seem to describe the same benchmark: a paper, its preprint, its Hugging Face dataset,
its GitHub repo, a blog post or report about it.

## For each candidate

1. **Read the source bundle first.** `search/work/bundles/<cid>.md` holds the text already fetched
   for the candidate: the paper's relevant passages, the dataset card, the README, or the page.
   Every entry needs at least one look at a primary source beyond the abstract; the bundle usually
   is one. Go to the sources yourself only when the bundle is missing or thin, or a field needs it:
   - Papers in paperclip (`paperclip_id` set, or an arXiv ID): `$PC scan /papers/<id>/content.lines
     "dataset" "available" "license" "github" "huggingface" "language" "country" "annotat" "teacher"
     "grade"`, then `$PC cat /papers/<id>/content.lines --lines A-B` around the hits. arXiv IDs are
     `arx_<id>`.
   - Other papers: WebFetch the arXiv abstract page, the DOI landing page, or the ACL Anthology page
     (if WebFetch isn't loaded, load it with ToolSearch `select:WebFetch`). `curl -sL` works for many
     landing pages too.
   - Hugging Face datasets: `curl -s https://huggingface.co/datasets/<org>/<name>/raw/main/README.md | head -150`.
   - GitHub repos: `gh api repos/<owner>/<repo>/readme -H "Accept: application/vnd.github.raw" | head -150`.
   - `$PC` is `uv run -q --no-project --python 3.12 --with requests,pyyaml,click,rookiepy python ~/.local/bin/paperclip`.
     If paperclip reports a rate limit, wait 60 seconds and retry.

2. **Decide.** It is an entry if it is in scope (the scope, edge cases and "Edge cases settled at
   checkpoint 1" in `docs/plan.md`: a
   generative model plays an educational role in natural language, in text or voice) and is either
   - a **benchmark**: test items plus a scoring method, released or described for reuse; or
   - an **evaluation framework**: a framework, rubric or taxonomy for judging a model's educational
     outputs.

   The kind follows what is described, not whether it was released: test items and scoring make a
   `benchmark` even when the items are withheld (`open_data: closed`); criteria or a rubric make an
   `eval_framework`. A withheld item set is a `benchmark` only when the paper presents it as one for
   others: it is named as a contribution (a benchmark or dataset the paper introduces) and either has a
   leaderboard, offers access on request, or states a plan to release. A stated size alone is not
   enough; a one-off study that tests models on its own unreleased items is `study_no_release`.
   When the items are withheld but a rubric is published in full, the rubric is the reusable part:
   make it an `eval_framework` with `open_data: described_only`. A student-work dataset counts when it carries human scores, labels or feedback
   that an AI's output can be checked against; raw student work with none is `training_data`. A
   paper about a system or method that also releases a test set others can reuse makes an entry for
   that test set; if it releases only training data or the system, it is `model_or_method`. Attacks
   and robustness tests on educational AI (adversarial essays against an AI grader, jailbreaks of a
   tutor) count when they release the attack items or a reusable protocol; so do bias and fairness
   audits that release their prompt sets (paired student profiles, name swaps). A suite that bundles
   existing datasets under one protocol or leaderboard is its own entry, with the parts listed in
   `adapted_from`; the parts keep their own entries. A competition dataset released only to
   participants or under competition-use terms is `open_data: gated`. A set where only a
   part is in scope (teacher-exam items inside a civil-service bank) is an entry when that part is
   separable and sizeable; describe the in-scope part in `summary` and `size`.

   Otherwise exclude it, with one of these reasons:
   - `study_no_release`: a one-off evaluation that releases no reusable set or rubric.
   - `user_or_impact_study`: how learners or teachers use or perceive a tool, or its effect on
     learning (surveys, interviews, pilots, A/B tests, RCTs).
   - `out_of_scope`: knowledge tracing and other non-generative educational data mining, AI-text or
     plagiarism detection, proctoring, general reasoning or knowledge suites not built for education,
     professional and medical exams, vision tasks with no educational output, video lectures, and
     sports, fitness or workplace coaching outside school physical education.
   - `training_data`, `model_or_method`, `survey`, `guidance`.
   - `mirror`: a copy or subset of another benchmark; name it.
   - `pre_2019`: released before 2019 and not used to evaluate generative models.
   - `too_thin`: a dataset-only upload with no paper and fewer than 50 items, **counted from the
     card or files**; or a web page that only says an evaluation happened, with no items, criteria
     or scoring described. A rubric published without a paper (by a ministry, NGO or company) is not
     too thin when its criteria and levels are spelled out: it is an `eval_framework` entry with a
     grey-literature venue.
   - `not_found`: the sources can't be reached **and** the abstract is too thin to fill the entry.
     When arXiv versions differ, describe the latest. A gated Hugging Face dataset's public card and
     file list may be read (the files themselves need approval): set `open_data: gated`. When only a few sample
     items are public (5 of 200), use `open_data: closed` and give the sample count in the notes.
     A benchmark known only from its abstract, with no release found, is still an entry when the
     abstract introduces it by name as the paper's contribution and describes its items and scoring:
     `confidence: low`, `open_data: unknown`, flagged. The withheld-items test above applies when
     the full text can be read and shows the items are kept private. When a
     paper's release link is dead, use `open_data: unknown`, give the dead link in `provenance.notes`,
     and flag it.
     An empty dataset card is not `not_found` if the files or the paper show the items: look at the
     file listing (`curl -s https://huggingface.co/api/datasets/<id>/tree/main`) before excluding.

   A dataset mirror or a paper's companion repo or blog post is not a separate entry: add its links
   and record IDs to the main entry, and log it `merged`; if the original has no entry yet, exclude it
   as `mirror`, naming the original. A reformatting or subset with no new items, labels or scoring is
   a mirror, whoever made it; new items, labels, languages or scoring make it an adaptation. A translation or adaptation by a different team is its own
   entry, with `adapted_from`. When a page and a paper describe the same evaluation, the paper is the
   entry and the page goes in `links.report`.

   A record's Hugging Face dataset is sometimes not the paper's own: dedup merges a dataset into any
   paper its card cites. Check that a dataset belongs to the benchmark before listing it in `links`,
   and note strays in `provenance.notes`.

   A one-off study that rates model outputs on a few named criteria is an `eval_framework` entry
   only when it defines them for reuse: each criterion has a definition or score levels, and the
   paper presents the rubric as a contribution or prints it in full (a table or appendix), even if
   the paper applies it only to its own system or method. It needs at least three criteria; fewer is
   `study_no_release`. A rubric borrowed from earlier work belongs to that work: merge into its entry,
   or exclude as `study_no_release` naming the source if it has none. A borrowed rubric the paper
   changes substantially (adds or redefines criteria, or moves it to a new task or language) is the
   paper's own entry, with the source in `adapted_from`; light rewording, rescaling or one added
   criterion is not. A rubric for rating educational material (question or lesson quality) or
   student work counts only when the paper applies it to AI output or AI grading, or presents it for
   that use; one used only by people on human work is `out_of_scope`. Criteria
   that are only named ("rated for accuracy, clarity and relevance on a 1-5 scale") make it
   `study_no_release`; flag it when the line is close. When only the abstract can be read, keep a
   framework the abstract presents as the paper's main contribution (`confidence: low`, flagged), and
   exclude one that is incidental to a study.

   Be careful with datasets in languages other than English and from low- and middle-income
   countries: a public question, dialogue or student-work dataset with a test split, or one the
   paper evaluates models on, is a benchmark even if it was built mainly for training.

3. **Check for an existing entry.** Other agents work in parallel. Before writing, `ls entries/` and
   `grep -il "<name>" entries/*.yaml`. If the benchmark already has an entry, add your record IDs to
   its `provenance.records` and any missing links; don't create a second file. If
   `entries/<id>.yaml` exists for a different benchmark, pick a more specific `id`.

4. **Write `entries/<id>.yaml`** following `schema/README.md` exactly, and put double quotes around
   any string that contains `: ` or ` #` (notes often do). Record only what the sources say:
   - Use `UNKNOWN` for countries the sources don't state, and say what's missing in
     `provenance.notes`.
   - Don't infer item-origin countries from author affiliations. Exam questions come from the exam's
     country; platform data from where the platform's users are, if stated.
   - `geography.curricula`: only a curriculum, standard or exam the source names.
   - `education_levels`: map grades to ISCED as `schema/README.md` says; "K-12" alone means primary,
     lower secondary and upper secondary; `unspecified` when the source gives no level.
   - `provenance.confidence`: `high` if you read the relevant parts of the full text, `medium` for
     abstract plus dataset card, `low` when key fields are guesses or unknown.
   - `license`: only a license you saw on the dataset card, repository, competition rules or the
     paper's data-availability statement; otherwise null.
   - `open_data`: `open` or `gated` only from a download link or access statement you saw (an
     abstract's "we release the data" with no link you could find is `unknown`, with a note); otherwise
     `unknown` (or `described_only` for a framework with no items). Use `closed` when the source says
     the items are withheld, proprietary or kept private; use `unknown` when it promises a release or
     says nothing. Never take it from the screening label.
   - `eval_methods`: when the source names no scoring method, give the one the items imply (answer
     keys mean `mcq_exact_match` or `automatic_metric`) and say in `provenance.notes` that you inferred it.
   - Leave out `card` and `signals`; scripts fill them.

5. **Validate.** Run `uv run scripts/validate.py 2>&1 | grep "<your entry ids>"` and fix every
   problem in your files.

6. **Log the decision.** Append one JSON line per candidate to `search/extraction/rN-bXXX.jsonl`
   (named after your batch file):

   ```json
   {"cid": "r1-c0012", "decision": "entry", "entry_id": "mathdial", "reason": "", "read_full_text": true, "needs_review": false, "review_note": ""}
   ```

   `decision` is `entry` (new file), `merged` (added to an existing entry; give its `entry_id`), or
   `exclude` (give the `reason` code and a few words). A candidate that holds two or more distinct
   benchmarks gets one line per entry, all with the same `cid`. The validator then warns that those
   entries share a paper ID; that is expected, so ignore it, and ignore warnings about entries that
   aren't yours. Set `needs_review: true`, with a one-line
   `review_note`, whenever you are unsure: an exclusion of a public dataset in a language other than
   English or from a low- or middle-income country, a `too_thin` or `not_found` call, a scope edge
   case, or facts you couldn't check. Review agents read every flagged decision.

## Limits

A Hugging Face dataset or GitHub repo with no paper needs one or two calls: read the card or README
(and the file listing if the card is empty). Make it an entry only if it describes test items and
how to score them for an in-scope task, with at least 50 items; exclude it as `too_thin` if it has
fewer (a stream of tiny datasets from one uploader is typical), and exclude it if it is a copy of
another benchmark (`mirror`), or holds model outputs, training data or agent traces. Don't search
for a paper that the card doesn't link.

The anchor entries in `entries/` (`mathdial.yaml`, `mrbench.yaml`, `m3exam.yaml`,
`persuade-2.yaml` and the others with `provenance.records` from the anchor set) show the expected
level of detail.

Bundles can be long: read a bundle with `head -c 20000` or `sed -n` ranges rather than all at once
when it is large, so the batch fits in your context.

Spend about three to five tool calls per candidate when the bundle is good, up to eight when it
isn't, so 50 to 90 for a batch of 15; go further only for benchmarks that are clearly in scope and
missing key facts. Don't edit files outside `entries/` and `search/extraction/`, except to add to
`data/claude_off_limits.yaml` and `search/missed_candidates.txt` (one line per likely benchmark you
noticed that is outside your batch and has no entry: name, venue or link, a few words). Never open a
URL listed in the off-limits file. Read that file before your first bundle: bundles were built before
it existed, so skip any bundle section whose heading names an off-limits URL. If a license or terms of use bar access
or use by Anthropic, Claude or AI systems, stop reading that source, don't use what you read there,
build the entry from the other sources (or exclude it as `not_found` if there are none), add the URL
to that file, and flag the decision. Create a new entry file only with a write that fails if the
file exists (Python `open(path, "x")`); if it fails, another agent got there first: read that entry
and merge into it rather than replacing it. Several agents
run at once: put helper scripts and temporary files only in your own folder,
`search/work/tmp/<batch>/` (for example `search/work/tmp/b042/`), never in a shared one. If a site
blocks automated access (a login wall, a bot check, a rate limit), don't work around it with spoofed
user agents or unofficial endpoints; say in `provenance.notes` what you couldn't check. Never read or print
`.env`, and don't run git. Finish every candidate in the batch, then report: entries created,
merged, excluded, flagged for review, and anything that needs a human look.

## Round 2: candidates the search missed

Round 2 batches (`search/work/rounds/r2/`) come from `search/missed_candidates.txt`: an agent noticed
each one while working on another candidate. They have no bundle and no records; the `note` says what
was noticed. For each:

1. Check for an existing entry first: `grep -ril` the name, arXiv ID, Hugging Face ID or repo in
   `entries/`. If one exists, log `merged` with that `entry_id` (adding any new link or record to it),
   or `exclude` as `mirror` if it is the same items.
2. Otherwise find the primary source yourself: the arXiv API (`curl -s
   "http://export.arxiv.org/api/query?search_query=ti:...&max_results=5"`), the Hugging Face API
   (`https://huggingface.co/api/datasets/<id>`), GitHub, the ACL Anthology, or WebFetch. Never run
   `$PC search`; `$PC cat` of a known paper is fine. Up to eight calls per candidate.
3. Decide by the same rules as round 1. An entry's `provenance.records` may be empty; put the
   source you used in `links` and say in `provenance.notes` that it came from the missed-candidates
   list. A candidate you can't find is `exclude` with reason `not_found`.

Log to `search/extraction/r2-bNNN.jsonl` in the same format.
