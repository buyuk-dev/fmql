---
$schema: wanda-ide/spec/1
id: '0019'
title: 'Add opt-in live tests of the semantic backend against a real embedding model'
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-17
depends_on: ['0006', '0010', '0014', '0043']
tags: [onboarding, tests, semantic]
ac:
  - id: ac-1
    text: 'The live tests run only when `FMQL_LIVE_TESTS=1` is set and an embedding model is configured; otherwise each is skipped and says what is missing.'
    state: open
  - id: ac-2
    text: 'The live tests reach the real model, and every other test still uses the fakes.'
    state: open
  - id: ac-3
    text: 'A live test indexes a small workspace of documents on clearly different topics with `fmql index --backend semantic`, and finds that it exits with code 0 and stores a vector size above 0.'
    state: open
  - id: ac-4
    text: 'A hybrid search and a dense-only search for text close to one document both return that document first.'
    state: open
  - id: ac-5
    text: '`make test-live` runs the live tests from the repository root, and `make help` lists it.'
    state: open
  - id: ac-6
    text: 'An `.env.example` in the semantic package lists, with empty values, the variables the live tests read.'
    state: open
  - id: ac-7
    text: '`make test` and CI never call a provider.'
    state: open
  - id: ac-8
    text: 'The Testing section of docs/fmql-semantic.md says how to run the live tests and what they need.'
    state: open
  - id: ac-9
    text: 'The semantic README says the same, briefly.'
    state: open
---

# Add opt-in live tests of the semantic backend against a real embedding model

## Goal

The semantic backend is only ever tested against fakes, so nothing checks it against a real model. Add tests a person can run on demand, once a model is set up.

## Notes

The repository must hold no key, no real provider URL and no model output. An Ollama server runs on this machine, with no embedding model yet; a person adds one once with `ollama pull nomic-embed-text`.

## Decisions

- [ ] The live runs use the local Ollama embedding model `nomic-embed-text`, so they need no key and cost nothing.
