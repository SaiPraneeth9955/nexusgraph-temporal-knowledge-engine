"""Rebuild the fictional corpus and its auditable workbench snapshot."""

import json
import sqlite3
import tempfile
from pathlib import Path
from time import perf_counter

from .extraction import Resolver
from .retrieval import investigate
from .store import Store

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data" / "meridian"
DEFAULT_DAY = "2025-08-20"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def seed(path: Path, corpus: Path = CORPUS) -> Store:
    manifest = read_json(corpus / "manifest.json")
    store = Store(path, Resolver(manifest["aliases"]))
    for row in manifest["documents"]:
        text = (corpus / row["file"]).read_text(encoding="utf-8")
        store.ingest(row["id"], row["title"], text, row["recorded"], row["source"])
    return store


def check_case(store, case):
    snapshot = store.graph(case["valid"], case["recorded"], history=True)
    claims = [row for row in snapshot["edges"] if row["to_name"] == "Beacon Gateway"
              and row["predicate"] == "OWNS"]
    owners = sorted({row["from_name"] for row in claims if row["status"] == "active"})
    state = "conflict" if any(row["status"] == "conflict" for row in claims) else (
        "supported" if owners else "missing"
    )
    expected = [case["owner"]] if case["owner"] else []
    passed = owners == expected and state == case.get("status", "supported")
    return {**case, "observed_owners": owners, "observed_state": state, "passed": passed}


def build_snapshot(destination: Path, results: Path) -> dict:
    reference = read_json(CORPUS / "reference.json")
    with tempfile.TemporaryDirectory(prefix="nexusgraph-") as directory:
        path = Path(directory) / "meridian.sqlite"
        started = perf_counter()
        store = seed(path)
        build_ms = round((perf_counter() - started) * 1000, 3)
        started = perf_counter()
        seed(path)
        duplicate_ms = round((perf_counter() - started) * 1000, 3)
        graph = store.graph(DEFAULT_DAY, DEFAULT_DAY, history=True)
        documents = store.documents()
        bodies = {row["id"]: store.passage(row["id"])["body"] for row in documents}
        provenance = all(
            bodies[row["version_id"]][row["start"]:row["end"]] == row["text"]
            for row in graph["edges"]
        )
        temporal = [check_case(store, case) for case in reference["temporal"]]
        resolution = []
        for a, ak, b, bk, expected in reference["resolution"]:
            stage = ak == bk and store.resolver.resolve(a, ak)[0] == store.resolver.resolve(b, bk)[0]
            exact = ak == bk and a.casefold() == b.casefold()
            resolution.append({"first": a, "second": b, "types": [ak, bk], "same": expected,
                               "exact": exact, "typed_alias": stage})
        question = reference["multiHop"]["question"]
        traces = {
            method: investigate(store, question, method, recorded=DEFAULT_DAY, valid=DEFAULT_DAY)
            for method in ("bm25", "iterative", "graph")
        }
        labels = reference["multiHop"]["evidence"]
        chain = []
        for a, relation, b in labels:
            edge = next(row for row in graph["edges"] if row["status"] == "active" and
                        (row["from_name"], row["predicate"], row["to_name"]) == (a, relation, b))
            chain.append(edge["id"])
        with store.connect() as connection:
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        evaluation = {"mode": "fictional fixture verification", "temporal": temporal,
                      "resolution": resolution, "provenance_valid": provenance, "sqlite_integrity": integrity,
                      "timing": {"build_ms": build_ms, "duplicate_ingest_ms": duplicate_ms,
                                 "store_bytes": path.stat().st_size, "sqlite_version": sqlite3.sqlite_version}}
        benchmark_file = ROOT / "evidence" / "hotpot-retrieval.json"
        benchmark = read_json(benchmark_file)["summary"] if benchmark_file.exists() else None
        snapshot = {"mode": "saved evidence", "name": "Meridian Systems", "graph": graph,
                    "documents": documents, "bodies": bodies, "evaluation": evaluation,
                    "question": question, "answer": reference["multiHop"]["answer"],
                    "chain": chain, "traces": traces, "benchmark": benchmark}
    write_json(destination, snapshot)
    write_json(results, evaluation)
    return snapshot
