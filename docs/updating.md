# Updating the catalog

What to run, in order, and why each step only pays for new work.

Every stage that calls a model keeps its "already done" set in a committed file, so a re-run sends
only new records, candidates, entries or terms. This holds on a fresh checkout too. The gitignored
`search/raw/` (API responses and fetched source text) and `search/work/` (full records with
abstracts, batch files, bundles) are caches: losing them costs time and free API calls, never model
calls. Every OpenAI call is recorded in `costs.csv`, and a run projected to pass the cap in
`scripts/costs.py` stops before it starts (`--allow-over` to override).

Record IDs are content hashes (DOI, arXiv ID, OpenAlex ID, PMC ID, Hugging Face ID, repo, page URL,
or the normalized title), so a record keeps its ID across runs and the indexes below stay valid.

## Order

1. **Search.** `uv run scripts/search_openalex.py` (`--count` first to check hit counts),
   `search_arxiv.py` (`--count` too), `search_hf_github.py`, `search_paperclip.py`. Run them one
   after another: each rewrites `search/log.csv`. paperclip allows 30 searches a day; a run keeps
   cached searches, skips the rest, and lists what it skipped. Queries live in `search/queries.yaml`; responses are cached in `search/raw/`.
2. **Grey literature.** Claude agents sweep the organizations and web queries in `search/queries.yaml`
   (`grey`) as `docs/grey.md` says, writing `search/grey/finds-*.jsonl` and `log-*.jsonl`. Then
   `uv run scripts/search_grey.py`.
3. **Dedup.** `uv run scripts/dedup.py` merges every track into one record per work and writes
   `search/records.csv` (committed, no abstracts) and `search/work/records.jsonl` (with abstracts).
4. **Calibrate the first pass.** `uv run scripts/calibration.py sample --set A`; agents label the
   batches as `docs/calibration.md` says; `calibration.py merge`. Then
   `uv run scripts/screen.py flex --stage title_abstract --gold --gold-set A` and
   `screen.py agree --stage title_abstract --gold-set A`. Fix the prompt (and bump its version in
   `STAGES`) until recall of the labelled entries is high enough; record the decision in
   `docs/screening-decisions.md`.
5. **Surveys first.** `screen.py flex --stage title_abstract --title-regex "survey|review|overview|landscape|systematic|scoping|state of"`,
   then `uv run scripts/search_survey_refs.py` and `dedup.py` again, so survey references join the
   one screening run.
6. **First pass.** `screen.py flex --stage title_abstract` (`--dry-run` prints the projected cost).
   The full pass finds surveys whose titles the regex missed, so run `search_survey_refs.py`,
   `dedup.py` and this step once more. The survey-reference track adds to its earlier output
   rather than replacing it. A merge can give a record a new ID (it gained a DOI, say); its
   screening then runs again under the new ID, and a calibration label on the old ID must be moved
   by hand (`calibration.py status` lists labels on IDs no longer in the records).
7. **Choose the strict model.** `calibration.py sample --set B`; label; merge. Run
   `screen.py flex --stage strict --gold --gold-set B --model <m>` for each candidate model and
   compare with `screen.py agree --stage strict --gold-set B --model <m> --vs-model <other>`. Set
   the chosen model in `STAGES["strict"]` in `scripts/screen.py`. If you revise the prompt from set
   B's misses, check it on set A (`--gold-set A`), which it wasn't tuned on. Aim for recall: a
   doubtful record costs one look in extraction, a dropped entry is lost. Record the numbers in
   `docs/screening-decisions.md`.
8. **Strict pass.** `screen.py flex --stage strict`.
9. **Spot-check exclusions.** `calibration.py sample --set C`; label; merge. A record labelled an
   entry here goes to extraction even though screening dropped it. If misses cluster in one
   first-pass exclusion reason, re-screen that reason with
   `screen.py flex --stage strict --rescue <reason>`.
   Then `screen.py flex --stage fulltext`: excluded records in `FULLTEXT_POOL` with open full text
   get a second look with release-focused excerpts (the text goes into the shared source cache,
   so bundles reuse it). Check it first with `--gold` and `screen.py agree --stage fulltext`, and
   revise `FULLTEXT_POOL` from set C's misses.
10. **Candidates.** `uv run scripts/candidates.py --round N`, with N one past the last round in
    `search/candidates.csv`. Records already grouped in an earlier round are skipped.
11. **Source bundles.** `uv run scripts/bundles.py --round N` fetches each candidate's paper text,
    dataset card, README or page once into `search/raw/` and writes `search/work/bundles/<cid>.md`
    for the agents. The card step reuses the same cache.
12. **Extraction.** Agents work the batches in `search/work/rounds/rN/` as `docs/extraction.md`
    says, logging one decision per candidate in `search/extraction/rN-bXXX.jsonl` and writing
    `entries/*.yaml`. The first batch or two is a pilot: check every entry, fix the instructions and
    the schema, then freeze them. `uv run scripts/extraction_status.py` shows progress.
13. **Review.** `uv run scripts/review_lists.py` lists weak entries and flagged exclusions with no
    review row yet; agents follow `docs/review.md`.
14. **Terms.** `uv run scripts/terms_mcq.py` writes the generated Accuracy term for multiple-choice
    entries. `uv run scripts/pass2_lists.py` lists entries with no `terms/<id>.yaml`; agents follow
    `docs/pass2.md`.
15. **Taxonomy.** `uv run scripts/cluster_terms.py` clusters every term (`--append` after a small
    addition keeps cluster ids stable); new terms are embedded through the Batch API, and a batch
    still running after `--wait` minutes is collected on the next run. Proposer and challenger
    agents follow `docs/taxonomy.md`; `uv run scripts/map_terms.py` maps only unmapped terms, on
    the Flex tier (`--dry-run` prints the projected cost).
16. **Cards.** `uv run scripts/build_cards.py test --ids a,b` to check the prompt, then `run`
    (`--dry-run` prints the projected cost first) writes every card field in one pass on the Flex
    tier, after review, so dropped entries cost nothing; `apply` writes the cards into
    `entries/*.yaml`. Entries whose card is filled are skipped. If Flex capacity stays short,
    `submit` and `collect` use the Batch API at the same price.
17. **Signals and related work.** `uv run scripts/fill_signals.py`, `uv run scripts/build_related.py`.
18. **Check and build.** `uv run scripts/validate.py`, `build_site.py`, `build_readme.py`,
    `build_skills_data.py`.

## Adding entries by hand

For evaluations the search can't reach. No model calls are needed except the term mapping.

1. **Entry.** Write `entries/<id>.yaml` as `docs/extraction.md` says, with `provenance.records: []`
   and a note saying where the facts came from. Check every link and set `open_data` from what you
   can reach today. A page-only evaluation is `venue: grey_literature` with `links.report`.
2. **Terms.** Write `terms/<id>.yaml` as `docs/pass2.md` says.
3. **Log.** Add one line per entry to `search/extraction/manual-<source>.jsonl` with the entry id
   and the page it came from.
4. **Constructs.** `uv run scripts/cluster_terms.py --append`, then `uv run scripts/map_terms.py`.
5. **Featured sets.** Set `featured: true` and add the set to `collections` in `data/about.yaml`.
6. **Check and build.** Step 18.

## Where each stage's state lives

| Stage | Committed (the done-set) | Local cache (gitignored) |
|---|---|---|
| Search | `search/queries.yaml`, `search/log.csv` | `search/raw/<track>/`, `search/work/<track>.jsonl` |
| Grey literature | `search/grey/finds-*.jsonl`, `log-*.jsonl` | `search/work/grey.jsonl` |
| Dedup | `search/records.csv` | `search/work/records.jsonl` |
| Calibration | `search/calibration.csv`, `search/calibration/*.jsonl` | `search/work/calibration/` |
| Screening | `search/screening.csv` (every stage and model) | `search/work/screen_results.jsonl` |
| Candidates | `search/candidates.csv` | `search/work/rounds/` |
| Bundles | none (cache only) | `search/raw/`, `search/work/bundles/` |
| Extraction and review | `entries/`, `search/extraction/*.jsonl` | |
| Terms | `terms/` | |
| Taxonomy | `taxonomy/` | `search/work/term_embeddings.npz` |
| Cards | the `card` block in `entries/*.yaml` | `search/raw/` |
| Spend | `costs.csv` | |
