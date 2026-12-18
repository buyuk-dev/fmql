---
$schema: wanda-ide/spec/2
id: 53
title: Ignore .env.local and other dotenv files, but keep .env.example trackable
status: done
priority: 2
tags:
  - tech-debt
from: 0043-keep-env-and-fmql-out-of-git-in-the-fmql-repository
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: 'Dotenv files named .env.local and similar stay committable (.gitignore:21). What is wrong: The new rule ignores only the exact name `.env`. The goal is to keep a dotenv file out of git, but `.env.local`, `.env.production` and similar names are not ignored; `git check-ignore` reports no match for `.env.local`. The dotenv loader takes any path through `--option env=PATH`, so a key in such a file can still be committed by accident. Why it matters: A credential committed by accident stays in git history, which is the harm the task exists to prevent. The most common variant of a dotenv name is the one still open. What to do: Ignore the other dotenv names as well, for example with `.env.*`, and re-include a committed template with `!.env.example`, so that any dotenv file is ignored while an example file stays trackable. Once fixed, `git check-ignore` matches `.env.local` and `packages/fmql-semantic/.env.dev`, and does not match `.env.example`.'
    state: done
description: The .gitignore rule matches only the exact name .env, so .env.local or .env.production can be committed with secrets. Cover all dotenv names, keeping the example template trackable.
runs:
  - 20261218T044841Z-0053-ignore-env-local-and-other-dotenv-files-but-keep
---

# Ignore .env.local and other dotenv files, but keep .env.example trackable

## Goal

Pay off the tech debt the review of 0043-keep-env-and-fmql-out-of-git-in-the-fmql-repository left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-1 of `reviews/0043.md`; the reviewer answered yes to: own-code.
- Filed by the harness, when the task landed.

## Report

- ac-1: Added `.env.*` and `!.env.example` to .gitignore. `git check-ignore -v` matches `.env.local` and `packages/fmql-semantic/.env.dev`, and does not match `packages/fmql-semantic/.env.example` (still tracked).
