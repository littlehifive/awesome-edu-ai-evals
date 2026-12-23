# Term extraction instructions (pass 2)

Pass 2 collects the evaluation terms each entry uses, as raw material for the construct taxonomy. Each agent gets a list of entry IDs and writes one file per entry, `terms/<entry-id>.yaml`, validated against `schema/terms.schema.json`.

## Which entries

Every entry except benchmarks scored only by multiple choice or exact match; those get a one-term file (accuracy) from `scripts/terms_mcq.py`, so don't write them by hand. Entries scored by automatic metrics are included, and their terms are the named metrics (BLEU, ROUGE-L, BERTScore).

Lists named `p2m-*` hold benchmarks scored only by automatic metrics (sometimes with exact match too). For these, record each named metric the source reports as a main score (accuracy, F1, QWK, BLEU, pass@1), with `level: metric`, and any per-trait or per-subtask scores the source defines. Spend about two tool calls per entry, up to four when the source is not in paperclip; the entry file and the paper's evaluation section are usually enough. If the source names no metric at all, record the scoring the entry implies (accuracy against the answer key, agreement with human scores) with `definition_verbatim: false`, and say in `notes` that the source names none.

## What a term is

Any named thing the entry judges a model's output on: a dimension (MRBench's "mistake identification", "providing guidance", "not revealing the answer"), a rubric criterion or trait (an essay-scoring trait such as "organization" or "conventions"), a principle, a rating-scale item, a safety category, a harm type, or a named metric (accuracy, QWK, BLEU). Not task categories or topic areas (algebra, grade 5 science) unless the entry scores them as evaluation criteria.

For each term record:

- `term`: the name exactly as the source writes it.
- `level`: `axis`, `dimension`, `criterion`, `principle`, `metric`, `category` (for example a harm category), or `other`, as the source frames it.
- `parent`: the term it sits under, if the source nests them (criterion under axis).
- `definition`: the source's own definition, copied verbatim, with `definition_verbatim: true`. If the source gives no definition, write a one-sentence paraphrase of how it is used and set `definition_verbatim: false`.
- `location`: where it is defined (section, table, appendix, page, or URL anchor).
- `scale`: how it is scored if stated (`binary`, `1-5 Likert`, `points per rubric item`).

Record every term at the level the source defines. A tutoring benchmark may have a handful of pedagogical dimensions plus item-specific rubric points: record the dimensions, and describe item-specific points in `notes` rather than listing them. For essay-scoring sets, record the holistic score and each scored trait.

## How

1. Read the entry file and its links. Find the evaluation section of the paper (for papers in paperclip: `$PC scan /papers/<id>/content.lines "rubric" "criteri" "dimension" "axis" "axes" "defin" "scale" "Likert"`, then `$PC cat` with `--lines` around the hits; without `--lines` it shows only a preview; `--full` prints the whole paper, which is rarely needed), or the rubric file in the GitHub repo or dataset card.
2. Write `terms/<entry-id>.yaml`:

   ```yaml
   entry: mrbench
   sources: [https://arxiv.org/abs/2412.09416]
   extracted: 2026-12-23   # today's date
   terms:
     - term: Mistake Identification
       level: dimension
       definition: "..."
       definition_verbatim: true
       location: Section 3, Table 1
       scale: "3-point (Yes / To some extent / No)"
   notes: Eight dimensions, each rated by annotators for every tutor response.
   ```

3. Run `uv run scripts/validate.py 2>&1 | grep "<entry-id>"` and fix problems in your files.

Spend about four tool calls per entry, up to eight when the source is not in paperclip or the definitions sit in a PDF figure, a supplement or a repository. Don't edit files outside `terms/`. Never open a source listed in `data/claude_off_limits.yaml`; use the paper or another allowed source instead, and if no allowed source describes the terms, write the terms from the entry's own description with `definition_verbatim: false`. If a site blocks automated access (a 403, a login wall, a bot check), don't work around it: don't retry it with another tool such as WebFetch or a different client; use another open copy (arXiv, the author's page, paperclip) or the abstract. Never run `$PC search`. Put temporary files only in `search/work/tmp/<your list name>/`. `$PC` is defined in `docs/extraction.md`. Never read or print `.env`, and don't run git.
