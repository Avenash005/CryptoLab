import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .engine import validate


EXAMPLES = Path(__file__).with_name("examples")
TEMPLATE = (EXAMPLES / "template.py").read_text(encoding="utf-8")
CAESAR = (EXAMPLES / "caesar.py").read_text(encoding="utf-8")


class Library:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connection() as db:
            db.execute("CREATE TABLE IF NOT EXISTS specifications "
                       "(algorithm INTEGER, version INTEGER, document TEXT, PRIMARY KEY(algorithm, version))")
            db.execute("CREATE TABLE IF NOT EXISTS studio_cases "
                       "(id INTEGER PRIMARY KEY, algorithm INTEGER, document TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS studio_runs "
                       "(id INTEGER PRIMARY KEY, algorithm INTEGER, document TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS notebook_links "
                       "(algorithm INTEGER, version INTEGER, entry INTEGER, PRIMARY KEY(algorithm, version, entry))")
            db.execute("CREATE TABLE IF NOT EXISTS notebooks "
                       "(id INTEGER PRIMARY KEY, revision INTEGER NOT NULL, document TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS pipelines (name TEXT PRIMARY KEY, payload TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS algorithms "
                       "(id INTEGER PRIMARY KEY, name TEXT UNIQUE COLLATE NOCASE, family TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS revisions "
                       "(algorithm INTEGER, version INTEGER, source TEXT, PRIMARY KEY(algorithm, version))")
            if not db.execute("SELECT 1 FROM algorithms LIMIT 1").fetchone():
                self._insert(db, "Caesar cipher", CAESAR, "caesar")
                self._insert(db, "Custom template", TEMPLATE, "template")

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    def _insert(self, db, name, source, family):
        ident = db.execute("INSERT INTO algorithms(name,family) VALUES (?,?)",
                           (self.name(name), family)).lastrowid
        db.execute("INSERT INTO revisions VALUES (?,1,?)", (ident, source))
        return ident

    @staticmethod
    def name(value):
        value = value.strip()
        if not 1 <= len(value) <= 80 or not value.isprintable():
            raise ValueError("Use a printable name of 1–80 characters.")
        return value

    def create(self, name, source=TEMPLATE):
        validate(source)
        with self.connection() as db:
            return self._insert(db, name, source, "custom")

    def items(self):
        with self.connection() as db:
            return db.execute("SELECT * FROM algorithms ORDER BY id").fetchall()

    def history(self, ident):
        with self.connection() as db:
            return db.execute("SELECT version,source FROM revisions WHERE algorithm=? "
                              "ORDER BY version DESC", (ident,)).fetchall()

    def rename(self, ident, name):
        with self.connection() as db:
            db.execute("UPDATE algorithms SET name=? WHERE id=?", (self.name(name), ident))

    def save(self, ident, source, expected, *, specification=None, name=None):
        validate(source)
        with self.connection() as db:
            latest = db.execute("SELECT version,source FROM revisions WHERE algorithm=? "
                                "ORDER BY version DESC LIMIT 1", (ident,)).fetchone()
            if latest["version"] != expected:
                raise ValueError("A newer revision exists. Reload the latest revision before saving.")
            changed = False
            if name is not None:
                name = self.name(name)
                changed = db.execute("UPDATE algorithms SET name=? WHERE id=? AND name<>? COLLATE BINARY",
                                     (name, ident, name)).rowcount > 0
            if specification is not None:
                previous = db.execute("SELECT document FROM specifications WHERE algorithm=? "
                                      "ORDER BY version DESC LIMIT 1", (ident,)).fetchone()
                changed = changed or not previous or json.loads(previous[0]) != specification
            if latest["source"] == source and not changed:
                return expected
            version = expected + 1
            db.execute("INSERT INTO revisions VALUES (?,?,?)", (ident, version, source))
            if specification is not None:
                db.execute("INSERT INTO specifications VALUES (?,?,?)",
                           (ident, version, json.dumps(specification, allow_nan=False)))
            return version
