"""One-shot SQLite backend snapshot: the whole database state as a single
context document (Markdown or JSON). Standard library only.

Usage:
    python snapshot_backend.py app.sqlite
    python snapshot_backend.py app.sqlite --format json --out ctx.json
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys

TRUNCATE = 60


def _trunc(value) -> str:
    text = repr(value)
    return text if len(text) <= TRUNCATE else text[:TRUNCATE - 3] + "..."


def snapshot(db_path: str, samples: int = 3) -> dict:
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    cur = con.cursor()
    tables = {}
    rows = cur.execute(
        "SELECT name, type, sql FROM sqlite_master "
        "WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' "
        "ORDER BY name").fetchall()
    for name, kind, sql in rows:
        info = {"kind": kind, "create_sql": sql}
        info["columns"] = [
            {"name": c[1], "type": c[2], "notnull": bool(c[3]),
             "default": c[4], "primary_key": bool(c[5])}
            for c in cur.execute(f"PRAGMA table_info('{name}')")]
        info["foreign_keys"] = [
            {"column": fk[3], "references": f"{fk[2]}({fk[4]})"}
            for fk in cur.execute(f"PRAGMA foreign_key_list('{name}')")]
        info["indexes"] = [
            {"name": ix[1], "unique": bool(ix[2]),
             "columns": [c[2] for c in
                         cur.execute(f"PRAGMA index_info('{ix[1]}')")]}
            for ix in cur.execute(f"PRAGMA index_list('{name}')")]
        info["row_count"] = cur.execute(
            f"SELECT COUNT(*) FROM '{name}'").fetchone()[0]
        sample_rows = cur.execute(
            f"SELECT * FROM '{name}' LIMIT ?", (samples,)).fetchall()
        col_names = [c["name"] for c in info["columns"]]
        info["sample_rows"] = [
            {k: _trunc(v) for k, v in zip(col_names, r)} for r in sample_rows]
        tables[name] = info
    con.close()
    return {"database": db_path, "tables": tables}


def to_markdown(snap: dict) -> str:
    lines = [f"# Backend snapshot: `{snap['database']}`", ""]
    lines.append(f"{len(snap['tables'])} table(s)/view(s).")
    for name, t in snap["tables"].items():
        lines += ["", f"## {t['kind']} `{name}`  ({t['row_count']} rows)", ""]
        lines.append("| column | type | notnull | default | pk |")
        lines.append("| --- | --- | --- | --- | --- |")
        for c in t["columns"]:
            lines.append(f"| {c['name']} | {c['type']} | {c['notnull']} "
                         f"| {c['default']} | {c['primary_key']} |")
        if t["foreign_keys"]:
            lines.append("")
            lines.append("Foreign keys: " + "; ".join(
                f"`{fk['column']}` -> `{fk['references']}`"
                for fk in t["foreign_keys"]))
        if t["indexes"]:
            lines.append("")
            lines.append("Indexes: " + "; ".join(
                f"`{ix['name']}`{' (unique)' if ix['unique'] else ''} on "
                f"{ix['columns']}" for ix in t["indexes"]))
        if t["sample_rows"]:
            lines.append("")
            lines.append("Sample rows:")
            for r in t["sample_rows"]:
                lines.append(f"- {r}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("database", help="path to a SQLite database file")
    ap.add_argument("--format", choices=("markdown", "json"),
                    default="markdown")
    ap.add_argument("--samples", type=int, default=3,
                    help="sample rows per table (default 3)")
    ap.add_argument("--out", help="write to a file instead of stdout")
    args = ap.parse_args()

    try:
        snap = snapshot(args.database, samples=args.samples)
    except sqlite3.Error as exc:
        print(f"error reading {args.database}: {exc}", file=sys.stderr)
        return 1

    output = (json.dumps(snap, indent=2, default=str)
              if args.format == "json" else to_markdown(snap))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(output)
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
