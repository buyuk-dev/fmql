---
$schema: wanda-ide/spec/1
id: '0040'
title: 'Test what the graph viewer shows and how its controls behave'
status: parked
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: ['0007']
tags: [onboarding, tests, viewer]
batch: viewer
ac:
  - id: ac-1
    text: 'A test builds a small workspace, makes a graph file of it with `fmql subgraph --format cytoscape --ids-only`, and loads that file in the viewer.'
    state: open
  - id: ac-2
    text: 'The status shows the file name and that workspace''s counts of nodes, isolated nodes and edges.'
    state: open
  - id: ac-3
    text: 'Each node is labelled with its id, and each edge with its field.'
    state: open
  - id: ac-4
    text: 'The drop hint is hidden.'
    state: open
  - id: ac-5
    text: 'A file holding only the elements object loads the same graph as the full file.'
    state: open
  - id: ac-6
    text: 'A file that is not JSON shows `parse error:` with its message, and keeps the graph already shown.'
    state: open
  - id: ac-7
    text: 'A `fmql subgraph --format raw` file gives what it gives today: an empty canvas and a `parse error:` status.'
    state: open
  - id: ac-8
    text: 'Typing in the search box marks each node whose id holds the text, in any case, and shows how many match.'
    state: open
  - id: ac-9
    text: 'Every element other than the matches and their direct neighbours is dimmed.'
    state: open
  - id: ac-10
    text: 'Text that matches nothing dims everything.'
    state: open
  - id: ac-11
    text: 'Escape clears the box, the count and the marks.'
    state: open
  - id: ac-12
    text: 'Pressing `/` outside the box puts the cursor in it.'
    state: open
  - id: ac-13
    text: 'Ticking hide isolated nodes hides the isolated node of a graph, and no other node.'
    state: open
  - id: ac-14
    text: 'Loading another file applies the search and the filter to it again.'
    state: open
  - id: ac-15
    text: 'Choosing each of the seven layouts causes no page error.'
    state: open
  - id: ac-16
    text: 'No test checks node positions after fcose or cose-bilkent, which place nodes at random.'
    state: open
  - id: ac-17
    text: 'Only test files change.'
    state: open
---

# Test what the graph viewer shows and how its controls behave

## Goal

The graph viewer has no tests. Pin that it shows what `fmql subgraph` writes, which files it reads, and its search, filter and layouts.
