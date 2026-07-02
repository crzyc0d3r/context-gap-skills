"""Create a small demo SQLite database to exercise the backend-snapshot
skill. Writes examples/demo.sqlite (gitignored).

    python examples/make_demo_db.py
    python skills/backend-snapshot/scripts/snapshot_backend.py examples/demo.sqlite
"""

from __future__ import annotations

import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "demo.sqlite")

SCHEMA = """
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    display_name TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE documents (
    id INTEGER PRIMARY KEY,
    owner_id INTEGER NOT NULL REFERENCES users(id),
    title TEXT NOT NULL,
    body TEXT DEFAULT '',
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE permissions (
    document_id INTEGER NOT NULL REFERENCES documents(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    role TEXT NOT NULL CHECK (role IN ('viewer','editor','owner')),
    PRIMARY KEY (document_id, user_id)
);
CREATE INDEX idx_documents_owner ON documents(owner_id);
"""

ROWS = {
    "users": [(1, "ada@example.com", "Ada"),
              (2, "grace@example.com", "Grace"),
              (3, "linus@example.com", "Linus")],
    "documents": [(1, 1, "Realtime sync design", "CRDTs vs OT trade-offs..."),
                  (2, 1, "Editor toolbar spec", "Buttons, states, shortcuts."),
                  (3, 2, "Auth architecture", "OAuth flow and session model.")],
    "permissions": [(1, 1, "owner"), (1, 2, "editor"), (2, 1, "owner"),
                    (3, 2, "owner"), (3, 3, "viewer")],
}


def main() -> None:
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO users (id, email, display_name) VALUES (?,?,?)",
                    ROWS["users"])
    con.executemany("INSERT INTO documents (id, owner_id, title, body) "
                    "VALUES (?,?,?,?)", ROWS["documents"])
    con.executemany("INSERT INTO permissions VALUES (?,?,?)",
                    ROWS["permissions"])
    con.commit()
    con.close()
    print(f"created {DB_PATH}")


if __name__ == "__main__":
    main()
