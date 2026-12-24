"""Use the pinned EvalForge SDK to gate a measured NexusGraph ablation."""

import argparse
import subprocess
import sys
from pathlib import Path

from nexusgraph.demo import read_json, write_json

REVISION = "bff713646dd090d9eba3d914b76440a7ae125c19"


def run(checkout: Path, output: Path):
    checkout = checkout.resolve()
    git_path = checkout.as_posix()
    git = ["git", "-c", f"safe.directory={git_path}", "-C", git_path]
    revision = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output([*git, "status", "--porcelain", "--", "src"], text=True).strip()
    if revision != REVISION or dirty:
        raise ValueError("Use the clean, pinned EvalForge SDK checkout")
    sys.path.insert(0, str(checkout / "src"))
    from evalforge.comparison import Policy, compare, gate

    data = read_json(Path("evidence/hotpot-retrieval.json"))
    metrics = data["cases"]

    def manifest(method):
        return {"id": method, "status": "complete", "case_count": len(metrics), "experiment": {
            "dataset_version": data["dataset_sha256"], "evaluator": "complete support chain",
            "evaluator_version": "1", "split": "holdout", "adapter": "nexusgraph-evidence",
            "seed": 6419, "deterministic": True, "options": {"retriever": method},
        }}

    def case_rows(method):
        return [
            {"case_id": row["id"], "group": row["group"], "slices": [row["type"]],
             "assessment": {"quality": row["methods"][method]["complete"], "safety_violation": False},
             "status": "failed" if row["methods"][method]["failure"] else "ok",
             "elapsed_ms": None, "trace": {"source": "evidence/hotpot-retrieval.json", "method": method},
             "origin": "saved_measurement", "output": row["methods"][method]}
            for row in metrics
        ]

    baseline, candidate = "graph", "graph-no-rank"
    comparison = compare(manifest(baseline), manifest(candidate), case_rows(baseline), case_rows(candidate))
    decision = gate(comparison, Policy(version="nexusgraph-rank-ablation", min_quality=.50, margin=.05))
    write_json(output, {"evalforge_revision": REVISION, "comparison": comparison, "decision": decision})
    if decision["status"] != "BLOCK":
        raise RuntimeError("Observed ranking regression did not trigger the test gate")
    print(f"{decision['status']}: complete chain delta {comparison['case_delta']:+.3f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--output", type=Path, default=Path("evidence/evalforge-ranking-gate.json"))
    args = parser.parse_args()
    run(args.checkout, args.output)
