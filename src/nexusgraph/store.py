"""Transactional document versions and provenance-backed graph queries."""

import hashlib
import json
import re
import sqlite3
from collections import defaultdict, deque
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from .extraction import FUNCTIONAL, Resolver, day, extract, normalize

MAX_BYTES = 256_000
MAX_GRAPH_ROWS = 2_000
DOC_KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}")
SCHEMA = """
CREATE TABLE IF NOT EXISTS configuration (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS document (
    id TEXT PRIMARY KEY, title TEXT NOT NULL, source TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS version (
    id TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES document(id),
    recorded_on TEXT NOT NULL, acquired_at TEXT NOT NULL, sha256 TEXT NOT NULL,
    body TEXT NOT NULL, parse_status TEXT NOT NULL, title TEXT NOT NULL, source TEXT NOT NULL,
    UNIQUE(document_id, recorded_on)
);
CREATE TABLE IF NOT EXISTS entity (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL, key TEXT NOT NULL,
    UNIQUE(kind, key)
);
CREATE TABLE IF NOT EXISTS chunk (
    id TEXT PRIMARY KEY, version_id TEXT NOT NULL REFERENCES version(id),
    start INTEGER NOT NULL, end INTEGER NOT NULL, text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS mention (
    id TEXT PRIMARY KEY, version_id TEXT NOT NULL REFERENCES version(id),
    entity_id TEXT NOT NULL REFERENCES entity(id), start INTEGER NOT NULL, end INTEGER NOT NULL,
    surface TEXT NOT NULL, decision TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS assertion (
    id TEXT PRIMARY KEY, version_id TEXT NOT NULL REFERENCES version(id),
    subject TEXT NOT NULL REFERENCES mention(id), object TEXT NOT NULL REFERENCES mention(id),
    predicate TEXT NOT NULL, start INTEGER NOT NULL, end INTEGER NOT NULL,
    valid_from TEXT, valid_to TEXT, CHECK(valid_to IS NULL OR valid_from < valid_to)
);
CREATE TABLE IF NOT EXISTS resolution_event (
    seq INTEGER PRIMARY KEY, mention_id TEXT NOT NULL REFERENCES mention(id),
    old_entity TEXT NOT NULL REFERENCES entity(id), new_entity TEXT NOT NULL REFERENCES entity(id),
    previous_decision TEXT NOT NULL, acquired_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS chunk_version ON chunk(version_id);
CREATE INDEX IF NOT EXISTS mention_entity ON mention(entity_id);
CREATE INDEX IF NOT EXISTS assertion_version ON assertion(version_id);
CREATE INDEX IF NOT EXISTS assertion_subject ON assertion(subject);
CREATE INDEX IF NOT EXISTS assertion_object ON assertion(object);
"""
LATEST = """v.recorded_on <= ? AND NOT EXISTS (
    SELECT 1 FROM version newer WHERE newer.document_id = v.document_id
    AND newer.recorded_on <= ? AND newer.recorded_on > v.recorded_on
)"""


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def uid(*parts: str) -> str:
    return digest("\0".join(parts))[:24]


def today() -> str:
    return datetime.now(UTC).date().isoformat()


class Store:
    def __init__(self, path: str | Path, resolver: Resolver | None = None):
        self.path = Path(path)
        with self.connect() as db:
            db.executescript(SCHEMA)
            if resolver is not None:
                db.execute("INSERT OR IGNORE INTO configuration VALUES ('aliases', ?)",
                           (json.dumps(resolver.aliases, sort_keys=True),))
            config = db.execute("SELECT value FROM configuration WHERE key = 'aliases'").fetchone()
        self.resolver = Resolver(json.loads(config["value"])) if config else (resolver or Resolver())

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def ingest(
        self, key: str, title: str, text: str, recorded: str, source: str = "local",
        *, deleted: bool = False,
    ) -> dict:
        if not DOC_KEY.fullmatch(key):
            raise ValueError("Document ID must be a safe slug")
        if not title.strip() or len(title) > 160 or not source.strip() or len(source) > 200:
            raise ValueError("Provide a title and source within the metadata limits")
        if len(text.encode()) > MAX_BYTES or "\0" in text or (not text.strip() and not deleted):
            raise ValueError("Invalid document content")
        day(recorded)
        if deleted and text:
            raise ValueError("Removal events require an empty body")
        content_hash = digest(text)
        version = uid(key, recorded, content_hash)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            same_day = db.execute(
                "SELECT id, sha256, parse_status, title, source FROM version "
                "WHERE document_id = ? AND recorded_on = ?", (key, recorded),
            ).fetchone()
            if same_day:
                if (same_day["sha256"], same_day["title"], same_day["source"]) == (
                    content_hash, title, source
                ):
                    return {"version": same_day["id"], "status": "duplicate"}
                raise ValueError("A different revision already exists on this recorded date")
            prior = db.execute(
                "SELECT id FROM version WHERE document_id = ? AND sha256 = ? AND parse_status = 'parsed' "
                "ORDER BY recorded_on DESC LIMIT 1", (key, content_hash),
            ).fetchone()
            claims = extract(text) if not prior else []
            db.execute("INSERT OR IGNORE INTO document VALUES (?, ?, ?)", (key, title, source))
            status = "deleted" if deleted else "parsed"
            db.execute("INSERT INTO version VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                version, key, recorded, datetime.now(UTC).isoformat(), content_hash, text, status,
                title, source,
            ))
            if prior:
                count = self._copy_derived(db, prior["id"], version)
                return {"version": version, "status": "reused", "assertions": count}
            for found in re.finditer(r"[^\r\n]+", text):
                if found.group().strip():
                    start, end = found.span()
                    db.execute("INSERT INTO chunk VALUES (?, ?, ?, ?, ?)", (
                        uid(version, str(start)), version, start, end, found.group(),
                    ))
            for claim in claims:
                mentions = []
                for mention in (claim.subject, claim.object):
                    canonical, decision = self.resolver.resolve(mention.name, mention.kind)
                    entity = self._entity(db, canonical, mention.kind)
                    mention_id = uid(version, str(mention.start), str(mention.end))
                    db.execute("INSERT OR IGNORE INTO mention VALUES (?, ?, ?, ?, ?, ?, ?)", (
                        mention_id, version, entity, mention.start, mention.end, mention.name, decision,
                    ))
                    mentions.append(mention_id)
                db.execute("INSERT INTO assertion VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                    uid(version, str(claim.start)), version, *mentions, claim.predicate,
                    claim.start, claim.end, claim.valid_from, claim.valid_to,
                ))
        return {"version": version, "status": status, "assertions": len(claims)}

    @staticmethod
    def _copy_derived(db, source: str, target: str) -> int:
        db.executemany("INSERT INTO chunk VALUES (?, ?, ?, ?, ?)", [
            (uid(target, str(row["start"])), target, row["start"], row["end"], row["text"])
            for row in db.execute("SELECT start, end, text FROM chunk WHERE version_id = ?", (source,))
        ])
        mentions = {}
        for row in db.execute("SELECT * FROM mention WHERE version_id = ?", (source,)).fetchall():
            new_id = uid(target, str(row["start"]), str(row["end"]))
            mentions[row["id"]] = new_id
            db.execute("INSERT INTO mention VALUES (?, ?, ?, ?, ?, ?, ?)", (
                new_id, target, row["entity_id"], row["start"], row["end"], row["surface"], row["decision"],
            ))
        assertions = db.execute("SELECT * FROM assertion WHERE version_id = ?", (source,)).fetchall()
        db.executemany("INSERT INTO assertion VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
            (uid(target, str(row["start"])), target, mentions[row["subject"]], mentions[row["object"]],
             row["predicate"], row["start"], row["end"], row["valid_from"], row["valid_to"])
            for row in assertions
        ])
        return len(assertions)
    @staticmethod
    def _entity(db, name, kind):
        key = normalize(name)
        if not key:
            raise ValueError("Empty entity name")
        entity = uid(kind, key)
        db.execute("INSERT OR IGNORE INTO entity VALUES (?, ?, ?, ?)", (entity, name, kind, key))
        return entity

    def correct(self, mention_id: str, canonical: str | None) -> str:
        """Set a reviewed canonical name, or reverse the latest correction."""
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT m.*, e.kind FROM mention m JOIN entity e ON e.id = m.entity_id WHERE m.id = ?",
                (mention_id,),
            ).fetchone()
            if not row:
                raise ValueError("Unknown mention")
            if canonical is None:
                event = db.execute(
                    "SELECT old_entity, previous_decision FROM resolution_event WHERE mention_id = ? "
                    "ORDER BY seq DESC LIMIT 1", (mention_id,),
                ).fetchone()
                if not event:
                    raise ValueError("No correction to reverse")
                entity, decision = event
            else:
                if len(canonical) > 96:
                    raise ValueError("Canonical names are limited to 96 characters")
                entity, decision = self._entity(db, canonical, row["kind"]), "reviewed correction"
            db.execute(
                "INSERT INTO resolution_event(mention_id, old_entity, new_entity, previous_decision, "
                "acquired_at) VALUES (?, ?, ?, ?, ?)",
                (mention_id, row["entity_id"], entity, row["decision"], datetime.now(UTC).isoformat()),
            )
            db.execute("UPDATE mention SET entity_id = ?, decision = ? WHERE id = ?",
                       (entity, decision, mention_id))
            return entity

    def documents(self) -> list[dict]:
        with self.connect() as db:
            return [dict(row) for row in db.execute(
                "SELECT id, document_id, title, source, recorded_on, acquired_at, sha256, "
                "parse_status, length(body) AS characters FROM version "
                "ORDER BY document_id, recorded_on DESC LIMIT ?", (MAX_GRAPH_ROWS,)
            )]

    def passage(self, version: str) -> dict | None:
        with self.connect() as db:
            row = db.execute("SELECT * FROM version WHERE id = ?", (version,)).fetchone()
            return dict(row) if row else None

    def graph(self, valid: str | None = None, recorded: str | None = None, *, history=False) -> dict:
        valid, recorded = day(valid or today()), day(recorded or today())
        with self.connect() as db:
            rows = db.execute(f"""
                SELECT a.*, sm.entity_id AS from_id, om.entity_id AS to_id, sm.surface AS from_mention,
                om.surface AS to_mention, sm.decision AS from_resolution, om.decision AS to_resolution,
                s.name AS from_name, o.name AS to_name, s.kind AS from_kind, o.kind AS to_kind,
                v.title, v.source, v.recorded_on, v.document_id,
                substr(v.body, a.start + 1, a.end - a.start) AS text,
                ({LATEST}) AS latest
                FROM assertion a JOIN version v ON v.id = a.version_id
                JOIN mention sm ON sm.id = a.subject JOIN mention om ON om.id = a.object
                JOIN entity s ON s.id = sm.entity_id JOIN entity o ON o.id = om.entity_id
                WHERE v.recorded_on <= ? ORDER BY v.recorded_on DESC, v.document_id, a.start
                LIMIT ?
            """, (recorded, recorded, recorded, MAX_GRAPH_ROWS + 1)).fetchall()
        truncated = len(rows) > MAX_GRAPH_ROWS
        edges = [dict(row) for row in rows[:MAX_GRAPH_ROWS]]
        targets = defaultdict(set)
        retractions = set()
        for edge in edges:
            if not edge.pop("latest"):
                edge["status"] = "superseded"
            elif not edge["valid_from"]:
                edge["status"] = "undated"
            elif edge["valid_from"] > valid or (edge["valid_to"] and valid >= edge["valid_to"]):
                edge["status"] = "outside interval"
            else:
                edge["status"] = "active"
                if edge["predicate"] == "RETRACTS_OWNERSHIP":
                    retractions.add((edge["from_id"], edge["to_id"]))
        for edge in edges:
            if edge["predicate"] == "OWNS" and edge["status"] == "active":
                if (edge["from_id"], edge["to_id"]) in retractions:
                    edge["status"] = "retracted"
            if edge["predicate"] in FUNCTIONAL and edge["status"] == "active":
                key, value = (edge["to_id"], edge["from_id"]) if edge["predicate"] == "OWNS" else (
                    edge["from_id"], edge["to_id"]
                )
                targets[(edge["predicate"], key)].add(value)
        nodes = {}
        visible = []
        for edge in edges:
            key = edge["to_id"] if edge["predicate"] == "OWNS" else edge["from_id"]
            if edge["status"] == "active" and len(targets.get((edge["predicate"], key), ())) > 1:
                edge["status"] = "conflict"
            if history or edge["status"] in ("active", "conflict"):
                visible.append(edge)
                for side in ("from", "to"):
                    entity_id = edge[f"{side}_id"]
                    nodes[entity_id] = {"id": entity_id, "name": edge[f"{side}_name"],
                                        "kind": edge[f"{side}_kind"]}
        return {"nodes": sorted(nodes.values(), key=lambda row: (row["name"], row["id"])),
                "edges": visible, "valid": valid, "recorded": recorded, "truncated": truncated}

    def chunks(self, recorded: str | None = None) -> list[dict]:
        recorded = day(recorded or today())
        with self.connect() as db:
            return [dict(row) for row in db.execute(
                f"SELECT c.*, v.title, v.source, v.document_id FROM chunk c "
                f"JOIN version v ON v.id = c.version_id WHERE {LATEST} "
                "ORDER BY c.id LIMIT ?", (recorded, recorded, MAX_GRAPH_ROWS),
            )]


def paths(edges: list[dict], seeds: list[str], depth: int = 2, limit: int = 40) -> list[list[dict]]:
    if not 1 <= depth <= 4 or not 1 <= limit <= 100:
        raise ValueError("Traversal budgets out of range")
    adjacency = defaultdict(list)
    for edge in sorted(edges, key=lambda row: (row["predicate"], row["id"])):
        if edge["status"] == "active" and edge["predicate"] != "RETRACTS_OWNERSHIP":
            adjacency[edge["from_id"]].append((edge["to_id"], edge))
            adjacency[edge["to_id"]].append((edge["from_id"], edge))
    queue = deque((seed, {seed}, []) for seed in dict.fromkeys(seeds[:8]))
    result = []
    while queue and len(result) < limit:
        node, visited, path = queue.popleft()
        for other, edge in adjacency[node][:16]:
            if other in visited:
                continue
            extended = [*path, edge]
            result.append(extended)
            if len(result) == limit:
                break
            if len(extended) < depth:
                queue.append((other, {*visited, other}, extended))
    return result
