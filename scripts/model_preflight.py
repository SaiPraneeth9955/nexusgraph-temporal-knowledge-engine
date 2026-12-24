"""Execute generation and extraction against the frozen fictional corpus."""

import json
import subprocess
import threading
from pathlib import Path
from statistics import mean
from time import perf_counter

from nexusgraph import models
from nexusgraph.demo import CORPUS, read_json, write_json
from nexusgraph.extraction import extract
from nexusgraph.model_extraction import select_claims

LABELS = {
    "ownership-2024-01-08.md": [3, 4, 5, 6],
    "ownership-2025-06-12.md": [3, 4, 5, 6, 7],
    "routing-2025-02-20.md": [3, 4, 5, 6, 7],
    "planned-2025-07-06.md": [3, 4, 5, 6, 7],
    "leadership-2025-04-15.md": [3, 4, 5, 6],
    "triage-2025-07-10.md": [3],
    "correction-2025-08-02.md": [3],
    "operations-2025-05-04.md": [3, 4, 5, 6, 7],
    "continuity-2025-05-18.md": [3, 4, 5, 6],
}


def measure_gpu(stop, readings):
    while not stop.is_set():
        try:
            sample = subprocess.run(
                ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=3, check=True,
            )
            readings.append(int(sample.stdout.strip().splitlines()[0]))
        except (OSError, subprocess.SubprocessError, ValueError, IndexError):
            return
        stop.wait(.35)


def lines_of(text, claims):
    return {text.count("\n", 0, claim.start) + 1 for claim in claims}


def compare():
    fixture = read_json(CORPUS / "reference.json")
    snapshot = read_json(Path("web/snapshot.json"))
    known = fixture["multiHop"]
    lookup = {edge["id"]: edge["text"] for edge in snapshot["graph"]["edges"]
              if edge["id"] in snapshot["chain"]}
    valid = {**lookup, "context": "The guide describes procedures for relay incidents."}
    queries = [
        (known["question"], known["answer"], valid),
        ("Which region houses Signal Relay's storage dependency?", known["answer"], valid),
        ("Who approved the regional storage budget?", None, valid),
    ]
    variants = {}
    for model in ("qwen3:4b", "qwen2.5-coder:3b"):
        observed = []
        for question, expected, evidence in queries:
            start = perf_counter()
            try:
                answer = models.answer_question(question, evidence, model=model)
            except models.ModelError as exception:
                answer = {"answer": None, "status": "model_error", "error": str(exception), "citations": []}
            observed.append({"question": question, "expected": expected, "result": answer,
                             "match": answer["answer"] == expected and answer["status"] in ("span-valid", "abstained"),
                             "complete_reference_chain": set(lookup) <= {row["id"] for row in answer["citations"]},
                             "cold_requested_ms": round((perf_counter() - start) * 1000, 2)})
        variants[model] = observed
    extracted = []
    for filename, labels in LABELS.items():
        text = (CORPUS / filename).read_text(encoding="utf-8")
        start = perf_counter()
        baseline = sorted(lines_of(text, extract(text)))
        baseline_ms = round((perf_counter() - start) * 1000, 3)
        start = perf_counter()
        try:
            assisted, stats = select_claims(text)
            result = sorted(lines_of(text, assisted))
        except models.ModelError as error:
            result, stats = [], {"error": str(error)}
        extracted.append({"source": filename, "expected": labels, "deterministic": baseline,
                          "assisted": result, "model_trace": stats, "baseline_ms": baseline_ms,
                          "assisted_ms": round((perf_counter() - start) * 1000, 2)})
    return {"answer_preflight": variants, "extraction": extracted,
            "baseline_mean_ms": mean(row["baseline_ms"] for row in extracted)}


if __name__ == "__main__":
    readings = []
    stop = threading.Event()
    thread = threading.Thread(target=measure_gpu, args=(stop, readings))
    thread.start()
    try:
        output = compare()
    finally:
        stop.set()
        thread.join()
    output["gpu_device_wide_samples_mib"] = readings
    output["peak_device_wide_mib"] = max(readings, default=None)
    write_json(Path("evidence/local-model.json"), output)
    print(json.dumps({"model_runs": {k: len(v) for k, v in output["answer_preflight"].items()},
                      "extraction_documents": len(output["extraction"]),
                      "peak_device_wide_mib": output["peak_device_wide_mib"]}))
