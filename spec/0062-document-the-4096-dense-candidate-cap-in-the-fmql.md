---
$schema: wanda-ide/spec/2
id: 62
title: Document the 4096 dense candidate cap in the fmql-semantic design doc
status: done
priority: 3
tags:
  - tech-debt
from: 0046-clamp-dense-search-fetch-k-so-semantic-search
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "Design doc omits the dense candidate cap (docs/fmql-semantic.md:102). What is wrong: The retrieval section says dense search returns the top `fetch_k` and gives the default as `max(k * 4, 50)` (line 108). It does not say dense candidates are now capped at 4096, so a `fetch_k` above 4096, set by the user or derived from a large k, is silently reduced. Why it matters: The doc is the user-facing description of how retrieval works. The cap changes what `--option fetch_k=N` and a large `-k` do, and it is documented only in ADR 0033. What to do: State in docs/fmql-semantic.md, next to the dense retrieval and fetch_k default lines, that dense candidates are capped at sqlite-vec's 4096 limit and that sparse search has no such cap."
    state: done
description: The retrieval section gives the fetch_k default but not that dense candidates are silently capped at 4096, so a larger fetch_k or -k is cut without notice. Only ADR 0033 records it.
batch: debt-docs
runs:
  - 20261218T193314Z-batch-debt-docs-0058
---

# Document the 4096 dense candidate cap in the fmql-semantic design doc

## Goal

Pay off the tech debt the review of 0046-clamp-dense-search-fetch-k-so-semantic-search left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-1 of `reviews/0046.md`; the reviewer answered yes to: introduced.
- Filed by the harness, when the task landed.

## Report

- ac-1: docs/fmql-semantic.md: the dense retrieval step says top `fetch_k`, at most 4096 (the sqlite-vec limit); the sparse step says it has no such cap; the Defaults line says a dense `fetch_k` above 4096 is capped. Matches ADR 0033 and `MAX_KNN_K` in dense.py.
