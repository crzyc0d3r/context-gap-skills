---
name: backend-snapshot
description: Produce a complete, single-document snapshot of a project database (tables, columns, foreign keys, indexes, row counts, sample rows) in one command. Use before writing any code that touches the backend, instead of discovering state through many partial listing/query calls that burn tokens and cause retry loops.
---

# Backend snapshot

Agents typically discover backend state through a series of partial
calls (list tables, describe one table, probe another query...), each
returning a fragment of the picture. Interleaving that with code-writing
burns tokens and invites retry loops when an assumption turns out wrong.

This skill front-loads the whole picture: one command emits a single
Markdown (or JSON) document describing the entire database, which then
serves as authoritative context for every subsequent edit.

```bash
python scripts/snapshot_backend.py path/to/app.sqlite               # Markdown to stdout
python scripts/snapshot_backend.py path/to/app.sqlite --format json
python scripts/snapshot_backend.py path/to/app.sqlite --out backend_context.md
python scripts/snapshot_backend.py path/to/app.sqlite --samples 5
```

The snapshot contains, per table: column names/types/nullability/
defaults/primary keys, foreign-key relationships, indexes, row count,
and a few truncated sample rows.

## Rules

- Regenerate the snapshot after running migrations; never rely on a
  stale one.
- Read the snapshot *before* proposing schema changes or queries; cite
  it when explaining a decision.
- Sample rows may contain user data -- do not copy them into places
  they should not go (logs, commits, external calls).
- SQLite is supported out of the box; the introspection queries are
  intentionally isolated in one script so other engines can be added.
