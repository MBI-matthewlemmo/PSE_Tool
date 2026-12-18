"""Small SQL adapter; SQLite is local, PostgreSQL uses optional psycopg 3."""
from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
 id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
 role TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
 token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id),
 expires_at TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS projects (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, version INTEGER NOT NULL,
 data TEXT NOT NULL, created_by TEXT NOT NULL REFERENCES users(id), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS subjects (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id), kind TEXT NOT NULL,
 parent_id TEXT, revision INTEGER NOT NULL, active INTEGER NOT NULL DEFAULT 1,
 created_by TEXT NOT NULL REFERENCES users(id), updated_by TEXT NOT NULL REFERENCES users(id),
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS revisions (
 subject_id TEXT NOT NULL REFERENCES subjects(id), revision INTEGER NOT NULL,
 data TEXT NOT NULL, author_id TEXT NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
 PRIMARY KEY(subject_id, revision)
);
CREATE TABLE IF NOT EXISTS reviews (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id), kind TEXT NOT NULL,
 subject_id TEXT NOT NULL, revision INTEGER, fingerprint TEXT NOT NULL, decision TEXT NOT NULL,
 comment TEXT NOT NULL, reviewer_id TEXT NOT NULL REFERENCES users(id), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dispositions (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id), item_id TEXT NOT NULL,
 finding_id TEXT NOT NULL, fingerprint TEXT NOT NULL, resolution TEXT NOT NULL,
 data TEXT NOT NULL, actor_id TEXT NOT NULL REFERENCES users(id), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS imports (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id), source_hash TEXT NOT NULL,
 design_revision TEXT NOT NULL, filename TEXT NOT NULL, source_text TEXT NOT NULL, data TEXT NOT NULL,
 state TEXT NOT NULL, created_by TEXT NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
 UNIQUE(project_id, source_hash, design_revision)
);
CREATE TABLE IF NOT EXISTS sources (
 id TEXT PRIMARY KEY, project_id TEXT REFERENCES projects(id), name TEXT NOT NULL,
 data TEXT NOT NULL, created_by TEXT REFERENCES users(id), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS bids (
 id TEXT PRIMARY KEY, source_id TEXT REFERENCES sources(id), identity_key TEXT NOT NULL,
 data TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS rule_versions (
 id TEXT PRIMARY KEY, rule_key TEXT NOT NULL, version TEXT NOT NULL, source_id TEXT NOT NULL REFERENCES sources(id),
 data TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, created_by TEXT NOT NULL REFERENCES users(id),
 created_at TEXT NOT NULL, UNIQUE(rule_key,version)
);
CREATE TABLE IF NOT EXISTS releases (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id), project_version INTEGER NOT NULL,
 idempotency_key TEXT NOT NULL, snapshot TEXT NOT NULL, snapshot_hash TEXT NOT NULL,
 actor_id TEXT NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
 UNIQUE(project_id,idempotency_key)
);
CREATE TABLE IF NOT EXISTS audit (
 id TEXT PRIMARY KEY, project_id TEXT REFERENCES projects(id), actor_id TEXT REFERENCES users(id),
 event TEXT NOT NULL, subject_id TEXT, data TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS subjects_project ON subjects(project_id,kind,active);
CREATE INDEX IF NOT EXISTS reviews_current ON reviews(project_id,kind,subject_id,fingerprint);
CREATE INDEX IF NOT EXISTS disposition_current ON dispositions(project_id,finding_id,fingerprint);
CREATE INDEX IF NOT EXISTS audit_project ON audit(project_id,created_at);
"""


class Connection:
    def __init__(self, raw, postgres=False):
        self.raw, self.postgres = raw, postgres

    def execute(self, statement, parameters=()):
        if self.postgres:
            statement = statement.replace("?", "%s")
        return self.raw.execute(statement, parameters)


class Database:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.url = os.environ.get("DATABASE_URL", "")
        self.postgres = self.url.startswith(("postgres://", "postgresql://"))
        self.path = self.root / "pse.sqlite3"
        with self.transaction() as connection:
            for statement in SCHEMA.split(";"):
                if statement.strip():
                    connection.execute(statement)

    def _connect(self):
        if self.postgres:
            try:
                import psycopg
                from psycopg.rows import dict_row
            except ImportError:
                raise RuntimeError("DATABASE_URL requires optional psycopg 3; local SQLite needs no package") from None
            raw = psycopg.connect(self.url, row_factory=dict_row)
        else:
            raw = sqlite3.connect(self.path, timeout=30)
            raw.row_factory = sqlite3.Row
            raw.execute("PRAGMA foreign_keys = ON")
        return Connection(raw, self.postgres)

    @contextmanager
    def transaction(self):
        connection = self._connect()
        try:
            connection.execute("BEGIN" if self.postgres else "BEGIN IMMEDIATE")
            yield connection
            connection.raw.commit()
        except BaseException:
            connection.raw.rollback()
            raise
        finally:
            connection.raw.close()

    @contextmanager
    def read(self):
        connection = self._connect()
        try:
            # A stable read snapshot is needed for exact dependency fingerprints.
            connection.execute("BEGIN ISOLATION LEVEL REPEATABLE READ" if self.postgres else "BEGIN")
            yield connection
        finally:
            connection.raw.rollback()
            connection.raw.close()
