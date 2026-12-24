"""Evaluate local multi-hop answer generation without retaining benchmark text."""

import hashlib
import json
import re
import statistics
import string
from collections import Counter
from pathlib import Path
from time import perf_counter

from nexusgraph import models
from nexusgraph.benchmark import rank_case, rows, sentence_metrics, support
from nexusgraph.demo import read_json, write_json

METHODS = ("hybrid", "graph-hybrid")
LIMIT = 48


def normalized(text):
    text = "".join(character for character in text.lower() if character not in string.punctuation)
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", text).split())


def score(answer, expected):
    left, right = normalized(answer or ""), normalized(expected)
    match = left == right
    if not match and ({left, right} & {"yes", "no", "noanswer"}):
        return int(match), 0
    overlap = (Counter(left.split()) & Counter(right.split())).total()
    return int(match), 2 * overlap / max(len(left.split()) + len(right.split()), 1)


def run():
    expected = read_json(Path("evidence/hotpot-cohort.json"))
    selected = sorted(expected["holdout"], key=lambda key: hashlib.sha256(
        ("nexus-answer-6419:" + key).encode()).hexdigest())[:LIMIT]
    write_json(Path("evidence/hotpot-answer-cohort.json"), {
        "dataset_sha256": expected["sha256"], "ids": selected, "model": models.CHAT, "methods": METHODS,
    })
    targets = set(selected)
    data = [row for row in rows(Path(".local/hotpot.parquet")) if row["id"] in targets]
    data.sort(key=lambda row: selected.index(row["id"]))
    staged = []
    cache = {}
    for start in range(0, len(data), 16):
        batch = data[start:start+16]
        try:
            vectors = models.embed([row["question"] for row in batch], query=True)
        except models.ModelError:
            vectors = [[] for _ in batch]
        for row, vector in zip(batch, vectors, strict=True):
            passages = {}
            retrieval = rank_case(row, vector, vector_cache=cache, selected_passages=passages)
            staged.append((row, passages, retrieval))
    try:
        models.embed(["unload"], unload=True)
    except models.ModelError:
        pass
    results = {key: [] for key in METHODS}
    checkpoint = Path(".local/hotpot-generation.jsonl")
    with checkpoint.open("w", encoding="utf-8") as log:
        for i, (row, passages, retrieval) in enumerate(staged):
            ordered = METHODS if i % 2 == 0 else METHODS[::-1]
            for method in ordered:
                items = passages[method]
                sources = {str(i): text for i, (_, text) in enumerate(items, 1)}
                keys = {str(i): key for i, (key, _) in enumerate(items, 1)}
                start = perf_counter()
                if retrieval["methods"][method]["failure"]:
                    response = {"answer": None, "status": "retrieval_error", "citations": []}
                else:
                    try:
                        response = models.answer_question(row["question"], sources, keep_alive="5m")
                    except models.ModelError:
                        response = {"answer": None, "status": "model_error", "citations": []}
                inference_ms = (perf_counter() - start) * 1000
                em, f1 = score(response["answer"], row["answer"])
                citation_rows = [keys[item["id"]] for item in response["citations"]]
                citation_metrics = sentence_metrics(citation_rows, support(row))
                result = {"id": row["id"], "type": row["type"], "status": response["status"],
                          "answer_em": em, "answer_f1": f1, "citation_f1": citation_metrics["f1"],
                          "joint_em": int(bool(em) and set(citation_rows) == set(support(row))),
                          "joint_f1": answer_joint(response["answer"], row["answer"], citation_rows, support(row)),
                          "inference_ms": round(inference_ms, 3)}
                results[method].append(result)
                log.write(json.dumps({"method": method, **result}) + "\n")
                log.flush()
            print(f"Generated both arms: {i + 1}/{len(staged)}", flush=True)
    try:
        models.request("/api/chat", {"model": models.CHAT, "messages": [], "keep_alive": 0})
    except models.ModelError:
        pass
    summary = {}
    for method, measured in results.items():
        summary[method] = {
            **{key: statistics.mean(row[key] for row in measured)
               for key in ("answer_em", "answer_f1", "citation_f1", "joint_em", "joint_f1")},
            "status": dict(Counter(row["status"] for row in measured)),
            "median_generation_ms": round(statistics.median(row["inference_ms"] for row in measured), 2),
        }
    write_json(Path("evidence/hotpot-answers.json"), {
        "n": len(selected), "model": models.CHAT, "summary": summary, "cases": results,
    })


def answer_joint(answer, expected, cited, gold):
    left, right = normalized(answer or ""), normalized(expected)
    overlap = (Counter(left.split()) & Counter(right.split())).total()
    support_hits = len(set(cited) & set(gold))
    if not overlap or not support_hits or (left != right and {left, right} & {"yes", "no", "noanswer"}):
        return 0
    precision = (overlap / len(left.split())) * (support_hits / len(set(cited)))
    recall = (overlap / len(right.split())) * (support_hits / len(set(gold)))
    return 2 * precision * recall / (precision + recall)


if __name__ == "__main__":
    run()
