---
$schema: wanda-ide/spec/1
id: '0007'
title: 'Open the graph viewer in a headless browser in the tests, offline'
status: parked
priority: 2
created: 2026-12-15
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests, viewer]
batch: viewer
ac:
  - id: ac-1
    text: 'A test can open `examples/viewer.html` in a headless browser.'
    state: open
  - id: ac-2
    text: 'A viewer test fails on any page error or console error.'
    state: open
  - id: ac-3
    text: 'The browser refuses every request that is not for a local file, so no viewer test reaches the network.'
    state: open
  - id: ac-4
    text: 'The tests load the viewer''s five scripts from local copies, at the versions the page pins, kept with their licences.'
    state: open
  - id: ac-5
    text: 'Without the browser installed, the viewer tests are skipped and say why.'
    state: open
  - id: ac-6
    text: '`make test` runs the viewer tests, and CI installs the browser so that they run there.'
    state: open
  - id: ac-7
    text: '`make lint` checks the viewer tests.'
    state: open
  - id: ac-8
    text: 'For users, the page loads its scripts from the CDN, as it does today.'
    state: open
---

# Open the graph viewer in a headless browser in the tests, offline

## Goal

The graph viewer has no tests, and cannot be tested as it is: it loads its scripts from a CDN, and the project has no browser test tool. Make it testable offline.

## Notes

Onboarding drove the page with Playwright 1.57.0 for Python and Chromium's headless shell, at 1280 by 800, loading files through the file input.

## Decisions

- [ ] The tests use Playwright for Python under pytest, with Chromium, as onboarding did.
- [ ] The page keeps loading its scripts from the CDN, and the tests answer those requests from local copies, so the page stays one portable file.
- [ ] The viewer tests live with the core tests and run in `make test`, skipped when Chromium is missing.
