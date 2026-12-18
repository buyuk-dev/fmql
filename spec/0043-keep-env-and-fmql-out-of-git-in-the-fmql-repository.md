---
$schema: wanda-ide/spec/1
id: '0043'
title: 'Keep .env and .fmql out of git in the fmql repository'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding]
ac:
  - id: ac-1
    text: 'The repository''s `.gitignore` lists `.env` and `.fmql/`.'
    state: done
  - id: ac-2
    text: 'Only `.gitignore` changes.'
    state: done
runs:
  - 20261218T004005Z-0043-keep-env-and-fmql-out-of-git-in-the-fmql-repository
---

# Keep .env and .fmql out of git in the fmql repository

## Goal

Neither a dotenv file nor a semantic index under `.fmql/` is ignored, so a key or an index could be committed by accident.

## Report

- ac-1: `.gitignore` now ends with a section "Local secrets (dotenv) and the semantic index" that lists `.env` (line 21) and `.fmql/` (line 22). Checked with `git check-ignore -v .env packages/fmql/.env .fmql/index.db packages/fmql-semantic/.fmql/x.db`: all four paths match one of those lines; before the change the same command matched nothing (exit 1).
- ac-2: `git status --short` shows only `.gitignore` among the repository's files (plus this task file, for its criterion states and this Report); `make format` reported 157 files unchanged, so the formatter added no other change. `.env.example` is not matched by the new rules, so example env files stay trackable.
