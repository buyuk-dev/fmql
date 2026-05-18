---
id: 0020
title: fmql-semantic's apsw shim auto-begins a transaction on the first DML statement
status: accepted
created: 2026-05-18
updated: 2026-05-18
related: [task 0009]
---

## Context

Task 0009 swaps `fmql-semantic`'s SQLite backend from stdlib `sqlite3` to `apsw`
via a thin compatibility shim (`fmql_semantic._sqlite`). The two libraries
disagree on transaction defaults, and the choice the shim makes is visible to
every caller (`storage/writer.py`, `storage/meta.py`, `backend.py`).

- **stdlib `sqlite3`** issues an implicit `BEGIN` before the first
  `INSERT`/`UPDATE`/`DELETE`/`REPLACE` and holds the transaction open until the
  caller invokes `Connection.commit()`. PRAGMAs, DDL, and `SELECT` don't open a
  transaction. This is what `fmql-semantic`'s existing code is written against:
  `upsert_batch` runs ~5 mutating statements per packet inside a loop, and the
  caller (`backend.py`) commits once per batch.

- **apsw** runs each statement in its own implicit autocommit transaction
  unless the caller has explicitly issued `BEGIN`. `Connection.commit()` is not
  even a method on apsw — transactions end when an explicit `COMMIT` is
  issued or the cursor is finalized. Under the WAL journal mode the existing
  code sets, this would translate to one fsync per mutating statement —
  `len(packets) * 5` fsyncs during a fresh build, versus one fsync per batch
  under stdlib.

The shim has to pick a transaction model. The choices are: (a) propagate
apsw's per-statement autocommit and let `commit()` be a no-op (correct,
catastrophically slow); (b) require call sites to bracket their own
transactions (a behavioral change every caller has to participate in,
contradicting the "thin compatibility shim" framing of task 0009); or
(c) mirror stdlib's lazy-BEGIN-on-DML semantics inside the shim.

## Decision

The shim auto-begins a transaction on the first DML statement when none is
open and ends it when the caller calls `commit()`.

- A statement is DML if its leading keyword (case-insensitive, after
  whitespace) is `INSERT`, `UPDATE`, `DELETE`, or `REPLACE`. PRAGMAs, DDL
  (`CREATE` / `DROP` / `ALTER`), `SELECT`, and explicit transaction control
  (`BEGIN` / `COMMIT` / `ROLLBACK`) fall through unchanged — they neither
  trigger an auto-BEGIN nor end an open transaction.
- The shim's `Connection.commit()` issues `COMMIT` iff
  `apsw.Connection.in_transaction` is true, so the call is idempotent and
  matches stdlib's tolerance of speculative commits.
- `Connection.close()` calls `commit()` before closing the underlying apsw
  connection so that uncommitted DML is persisted on a clean close
  (also matching stdlib's `autocommit=False` close-time behavior).

This is implemented in `packages/fmql-semantic/src/fmql_semantic/_sqlite.py`
via a leading-keyword sniff (`_is_dml`) called from `execute` /
`executemany`. The mechanism is intentionally simple — a one-keyword regex
substitute on the SQL string — because the actual call sites in
`fmql-semantic` are fixed and small.

## Consequences

- Existing `fmql-semantic` code that says `conn.commit()` after a batch of
  inserts retains its stdlib-shaped meaning and performance characteristics.
  No call site changes for transaction control.
- `PRAGMA journal_mode=WAL` (silently ignored inside a transaction by SQLite)
  keeps working because PRAGMA is not DML and thus runs outside any auto-BEGIN.
- The keyword sniff is order-sensitive: a write that doesn't start with one
  of the four DML keywords (e.g. `WITH cte AS (...) INSERT INTO ...`) would
  not auto-BEGIN. fmql-semantic doesn't write CTE-prefixed statements today;
  future authors widening the shim should add the keyword (or move to a
  fuller parser) at that point.
- Multi-statement SQL strings (statements separated by `;`) are not
  decomposed by the shim. apsw rejects them via `Cursor.execute` anyway (each
  cursor takes one statement); call sites already pass one statement per call.

## Alternatives considered

1. **Per-statement autocommit (apsw default).** Rejected: a fresh-build
   indexing run would issue thousands of fsyncs instead of dozens. The
   correctness story is fine; the performance story isn't.
2. **Bracketed transactions at call sites via `with conn:` (apsw idiom).**
   Rejected: the task's compatibility-shim framing means call sites stay
   sqlite3-shaped. Pushing transaction management out of the shim would
   contradict that and force changes to `writer.py` / `backend.py` / a future
   plugin author's mental model.
3. **Wrap every connection in an apsw SAVEPOINT-based context manager and
   collapse `commit()` to "exit the context".** Rejected: SAVEPOINTs nest;
   the shim would need to track nesting depth; idempotent `commit()` becomes
   strange. The leading-keyword sniff is simpler for the scope at hand.
4. **Sniff against a larger keyword set (CTE-prefixed writes, `MERGE`,
   etc.).** Deferred: fmql-semantic doesn't issue these. Widen the set when a
   call site needs it; YAGNI today.
