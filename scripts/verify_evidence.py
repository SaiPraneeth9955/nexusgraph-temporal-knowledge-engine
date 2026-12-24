"""Recompute metrics from released per-case measurements and check provenance."""

import json
from pathlib import Path

from nexusgraph.benchmark import CHECKSUM, REVISION, summarize
from nexusgraph.demo import CORPUS, read_json, seed
from nexusgraph.store import digest


def verify():
    cohort = read_json(Path("evidence/hotpot-cohort.json"))
    benchmark = read_json(Path("evidence/hotpot-retrieval.json"))
    assert cohort["sha256"] == benchmark["dataset_sha256"] == CHECKSUM
    assert cohort["revision"] == benchmark["dataset_revision"] == REVISION
    assert set(cohort["development"]).isdisjoint(cohort["holdout"])
    assert len(cohort["holdout"]) == len(benchmark["cases"])
    assert set(cohort["holdout"]) == {row["id"] for row in benchmark["cases"]}
    assert summarize(benchmark["cases"]) == benchmark["summary"]
    saved = read_json(Path("web/snapshot.json"))
    assert saved["benchmark"] == benchmark["summary"]
    for row in saved["documents"]:
        assert digest(saved["bodies"][row["id"]]) == row["sha256"]
    import tempfile

    with tempfile.TemporaryDirectory() as temp:
        store = seed(Path(temp) / "verify.sqlite", CORPUS)
        fresh = store.graph(saved["graph"]["valid"], saved["graph"]["recorded"], history=True)
        assert fresh == saved["graph"]
    generation_file = Path("evidence/hotpot-answers.json")
    if generation_file.exists():
        gen = read_json(generation_file)
        gen_cohort = read_json(Path("evidence/hotpot-answer-cohort.json"))
        assert set(gen_cohort["ids"]) <= set(cohort["holdout"])
        for case_rows in gen["cases"].values():
            assert len(case_rows) == gen["n"] == len(gen_cohort["ids"])
            assert {row["id"] for row in case_rows} == set(gen_cohort["ids"])
    print(json.dumps({"held_out": len(cohort["holdout"]), "provenance": "verified"}))


if __name__ == "__main__":
    verify()
