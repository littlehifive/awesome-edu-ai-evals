# Grey-literature sweep instructions

Some education evaluations are published only as blog posts, reports, program pages or competition
pages, which the paper and dataset searches don't reach. The sweep looks for them in a bounded way:
the organizations and web queries in `search/queries.yaml` (`grey`), plus one hop of snowballing.
Papers and released datasets stay the catalog's main evidence: when a page describes an evaluation
that also has a paper or dataset, record the page with the paper's DOI or arXiv ID, the dataset's
Hugging Face ID or the repository, so dedup merges them and the paper or dataset becomes the entry.

Each agent gets a list of organization and query ids (its batch).

## What to look for

A page that describes an evaluation of a generative model in an educational role (the scope in
`docs/plan.md`): a test set, a benchmark, a rubric or framework for judging outputs, a labelled
dataset of student work or tutoring sessions, or a competition whose data scores models. Record it
if it gives some detail: what the items are, how many, how outputs are scored, or the named criteria.

Don't record: product announcements, opinion pieces, user or impact studies (how students use a
tool, effects on learning, RCTs), policy guidance, or pages that only say "we evaluated our tool".

## How

For an **organization** (`org-*`), at most 5 tool calls:

1. Search the organization's site: WebSearch with `site:<site>` and words such as "evaluation",
   "benchmark", "rubric", "dataset", "evals" (for AI labs, add "education" or "learning").
2. Open the one or two most promising pages (research, blog or publications pages) with WebFetch.
3. Record every qualifying page you found.

For a **web query** (`web-*`), at most 3 tool calls: run the query with WebSearch, open the most
promising results, record what qualifies.

**Snowballing**: if a find points to an organization that isn't in the list and that clearly
publishes evaluations, note it in your log line (`new_orgs`). Don't sweep it yourself; it may be
added to a later batch, at most 15 in all.

## Output

Append finds to `search/grey/finds-<batch>.jsonl`, one per page:

```json
{"query_id": "org-khan-academy", "url": "https://blog.khanacademy.org/...", "title": "...", "org": "Khan Academy", "year": 2025,
 "description": "Two to four sentences in your own words: what is evaluated, what the items are and how many, how outputs are scored, and whether the data or rubric is public.",
 "excerpt": "A short verbatim passage from the page that shows the evaluation.",
 "doi": null, "arxiv_id": null, "hf_id": null, "github_repo": null}
```

`doi`, `arxiv_id`, `hf_id` (`org/name`) and `github_repo` (`owner/repo`) only when the page links to
them. Append one line per organization or query covered to `search/grey/log-<batch>.jsonl`:

```json
{"query_id": "org-khan-academy", "kind": "org", "target": "khanacademy.org", "calls": 4, "finds": 2, "new_orgs": ["Example Org (example.org): found via ..."], "date": "2027-01-04"}
```

Cover every id in your batch, even when you find nothing (`finds: 0`). Edit only your two files.
Never read or print `.env`, and don't run git. Report the finds per id and the suggested new
organizations.
