---
$schema: wanda-ide/spec/1
id: '0006'
title: 'Keep the semantic tests off the network'
status: todo
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests, semantic]
batch: semantic
ac:
  - id: ac-1
    text: 'Running the fmql-semantic tests makes no network request.'
    state: open
  - id: ac-2
    text: 'Only test files change.'
    state: open
---

# Keep the semantic tests off the network

## Goal

Importing LiteLLM fetches its model price map from the internet, and the semantic tests import it before every test. Stop that, so the suite runs offline.

## Notes

Setting `LITELLM_LOCAL_MODEL_COST_MAP=True` before LiteLLM is first imported skips the fetch. Setting it in a fixture is too late.
