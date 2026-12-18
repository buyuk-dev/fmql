---
$schema: wanda-ide/spec/1
id: '0006'
title: 'Keep the semantic tests off the network'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests, semantic]
batch: semantic
ac:
  - id: ac-1
    text: 'Running the fmql-semantic tests makes no network request.'
    state: done
  - id: ac-2
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T002737Z-batch-semantic-0006
---

# Keep the semantic tests off the network

## Goal

Importing LiteLLM fetches its model price map from the internet, and the semantic tests import it before every test. Stop that, so the suite runs offline.

## Notes

Setting `LITELLM_LOCAL_MODEL_COST_MAP=True` before LiteLLM is first imported skips the fetch. Setting it in a fixture is too late.

## Report

- ac-1: `packages/fmql-semantic/tests/conftest.py` sets `LITELLM_LOCAL_MODEL_COST_MAP=True` before anything imports LiteLLM. `test_offline.py` imports LiteLLM in a subprocess with sockets blocked: 0 network attempts with the setting, more than 0 without it.
- ac-2: Only files under `packages/fmql-semantic/tests` changed for this task.
