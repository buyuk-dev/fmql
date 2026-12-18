---
$schema: wanda-ide/spec/2
id: 61
title: Make the fmql README's date paragraph state the date forms Cypher accepts
status: done
priority: 2
tags:
  - tech-debt
from: 0042-say-in-the-fmql-readme-and-skill-that-a-where-cannot-compare-a-field-with-a-fixed-date
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "Date paragraph says Cypher has no date value (packages/fmql/README.md:203). What is wrong: The new paragraph opens 'Cypher in fmql has no date value', but the README lists date sentinels (today+0d, today-7d, now+1h) that do produce dates: `t.due = today+0d` matches a file whose due is today. Why it matters: A reader takes 'no date value' to mean the sentinels are not dates, which contradicts the sentinel list two lines above and the skill's 'gives a date'. The accurate claim is narrower: there is no date literal. What to do: Say 'Cypher in fmql has no date literal' (or equivalent), so the paragraph agrees with the sentinel list and with .wanda/architecture/documents.md:48."
    state: done
  - id: ac-2
    text: "Relative-date rule admits now+Nd, which matches nothing (packages/fmql/README.md:203). What is wrong: The paragraph says a date field 'can be compared only with a relative date that has a d or w offset'. now+1d and now-7d also carry a d or w offset, and `t.due < now+1d` is accepted and silently matches no file. The skill says `now` gives a date and time, and names today, yesterday and tomorrow as the date forms, so the two documents differ on this form. Why it matters: A reader who follows the README's rule will write now+1d against a date field, get an empty result with no error, and conclude the data is missing. The skill's wording is the accurate one, and the README's sentence does not carry it. What to do: Name the words the rule covers, as the skill does: today, yesterday or tomorrow with a d or w offset. Say that now gives a date and time, so now+1d is not a date comparison."
    state: done
description: The paragraph says Cypher has no date value and admits now+Nd, which matches nothing. Readers doubt the sentinels or write now+1d and get silent empty results.
batch: debt-docs
runs:
  - 20261218T193314Z-batch-debt-docs-0058
---

# Make the fmql README's date paragraph state the date forms Cypher accepts

## Goal

Pay off the tech debt the review of 0042-say-in-the-fmql-readme-and-skill-that-a-where-cannot-compare-a-field-with-a-fixed-date left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-1 of `reviews/0042.md`; the reviewer answered yes to: introduced, own-code.
- ac-2: review-2 of `reviews/0042.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.

## Report

- ac-1: packages/fmql/README.md date paragraph now says 'no date literal'.
- ac-2: The paragraph now names `today`, `yesterday` or `tomorrow` with a `d` or `w` offset as the date forms, and says `now` or an `s`/`m`/`h` offset gives a date and time, so `t.due < now+1d` matches nothing. Wording follows packages/fmql/skills/fmql/SKILL.md:47.
