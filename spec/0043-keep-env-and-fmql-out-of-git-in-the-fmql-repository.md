---
$schema: wanda-ide/spec/1
id: '0043'
title: 'Keep .env and .fmql out of git in the fmql repository'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding]
ac:
  - id: ac-1
    text: 'The repository''s `.gitignore` lists `.env` and `.fmql/`.'
    state: open
  - id: ac-2
    text: 'Only `.gitignore` changes.'
    state: open
---

# Keep .env and .fmql out of git in the fmql repository

## Goal

Neither a dotenv file nor a semantic index under `.fmql/` is ignored, so a key or an index could be committed by accident.
