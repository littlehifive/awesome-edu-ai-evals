# Review instructions (after pass 1)

Pass-1 agents worked fast and in parallel, so some entries rest on abstracts, some guess at access, and some stretch the scope. A review agent gets a list of entry IDs, and of excluded candidates flagged `needs_review`, and checks each one against its sources. Review agents run on a stronger model than extraction, so they are a second opinion, not a repeat.

## Before you start

- Read `docs/extraction.md` in full. Its rules grew during extraction (withheld item sets, rubric
  floor, borrowed rubrics, `closed` versus `unknown`, rubrics used only on human work): apply the
  current text, even where an extraction agent followed an older version.
- Read `data/claude_off_limits.yaml` and never open a source it lists; bundles in
  `search/work/bundles/` were built before it, so skip any section that names one of its URLs.
- If a site blocks automated access, don't work around it (no spoofed user agents or unofficial
  endpoints); say what you couldn't check in `provenance.notes`. Never set a browser-like User-Agent
  header (no `curl -A "Mozilla..."`, no browser headers in Python); use the tool's default or a plain
  name such as `awesome-edu-ai-evals`. A 403, login wall or bot check is a block: don't retry the page
  with another tool or client (WebFetch included); use another open copy (arXiv, the author's page,
  paperclip) or the abstract.
- Never run `$PC search`; `$PC cat` of a known paper is fine.
- Put helper scripts and temporary files only in `search/work/tmp/<your list name>/`.

## Deep and quick lists

`scripts/review_lists.py` writes two kinds of list. A deep list (`rv-XX`) holds entries that rest on
thin evidence (low confidence, full text not read, or no paper link): open the sources and check the
facts, as below. A quick list (`rq-XX`) holds flagged entries that already have full text and a paper
link, and flagged exclusions. For those, start from the extraction log line (`grep '"<cid or id>"'
search/extraction/r*-b*.jsonl`; its `review_note` says why it was flagged), the entry file and the
candidate's bundle, and decide the scope question the flag raises. Open a source only when those
don't settle it: aim for one or two tool calls per item.

## For each entry

1. **Scope.** Re-read the scope and the two entry kinds in step 2 of `docs/extraction.md`. Drop the entry if it is:
   - a one-off study whose items aren't released or described for reuse (`study_no_release`);
   - a study of how learners or teachers use a tool or of its effect on learning, with no reusable items or rubric (`user_or_impact_study`);
   - mainly out of scope: knowledge tracing or other non-generative educational data mining, AI-text or plagiarism detection, proctoring, a general reasoning or knowledge suite where school content is a minor slice, professional or medical exams, vision tasks with no educational output (`out_of_scope`);
   - a corpus, training set, model-output dump, or copy of another benchmark (`training_data`, `mirror`);
   - too thin: no paper and fewer than 50 items, or an empty or one-line card (`too_thin`, `not_found`).
2. **Facts.** If `read_full_text` is false, open the paper (paperclip, WebFetch, or `curl -sL`) or the dataset card and check `open_data`, `license`, item languages, item-origin and lead-institution countries, `curricula`, `education_levels`, `item_provenance`, `eval_methods`, and `size`. Fix what is wrong, set `read_full_text: true` if you read it, and update `confidence` and `notes`. `open_data` and `license` must come from a link or statement you saw; otherwise `unknown` and null.
3. **Duplicates.** `uv run scripts/validate.py` reports entries that share a DOI, arXiv ID, or Hugging Face dataset. Merge them into the better entry: keep one file, combine `provenance.records` and links, and delete the other.

4. **Flagged exclusions.** For each excluded candidate flagged `needs_review`, read its log line and
   its sources and decide again. If it should be an entry, write it as `docs/extraction.md` says and
   log `"action": "restored"`; otherwise log `"action": "keep_excluded"` with the reason.

## Logging

Append one line per entry to `search/extraction/review-<your list name>.jsonl`:

```json
{"entry_id": "mathdial", "cid": "", "action": "keep" | "fixed" | "dropped" | "merged" | "restored" | "keep_excluded", "into": "", "reason": "", "read_full_text": true}
```

For `dropped`, delete `entries/<id>.yaml` and give the reason code plus a few words. For `merged`, give `into`. Before deleting an entry, `grep -l "<id>" entries/*.yaml` and remove it from any other entry's `adapted_from`.

Spend about three to five tool calls per entry. Edit only `entries/` and your review log. Never read or print `.env`, and don't run git. Run `uv run scripts/validate.py` at the end and fix every problem in the entries you touched.
