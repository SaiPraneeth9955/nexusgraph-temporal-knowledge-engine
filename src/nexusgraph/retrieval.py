"""Comparable passage ranking and graph-derived evidence."""

import math
import re
from collections import Counter
from time import perf_counter

from . import models
from .extraction import normalize
from .store import Store, paths

METHODS = ("bm25", "dense", "hybrid", "iterative", "graph", "graph-hybrid")
STOP = frozenset("a an and are as at by do does did for in is it of on or that the to was what where which when who with".split())


def tokens(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", text.casefold())


class Lexical:
    def __init__(self, texts: list[str]):
        self.bags = [Counter(tokens(text)) for text in texts]
        self.lengths = [bag.total() for bag in self.bags]
        self.average = sum(self.lengths) / max(len(texts), 1) or 1
        self.frequency = Counter(word for bag in self.bags for word in bag)

    def scores(self, query: str) -> list[float]:
        query_words = set(tokens(query)) - STOP
        weights = {
            word: math.log1p((len(self.bags) - self.frequency[word] + .5) /
                             (self.frequency[word] + .5)) for word in query_words
        }
        return [
            sum(weights[word] * count * 2.2 / (count + 1.2 * (.25 + .75 * length / self.average))
                for word in sorted(query_words) if (count := bag[word]))
            for bag, length in zip(self.bags, self.lengths, strict=True)
        ]


def rank(scores: list[float]) -> list[int]:
    return sorted(range(len(scores)), key=lambda index: (-scores[index], index))


def fuse(*rankings: list[int]) -> dict[int, float]:
    scores: dict[int, float] = {}
    for ranking in rankings:
        for position, item in enumerate(ranking, 1):
            scores[item] = scores.get(item, 0) + 1 / (30 + position)
    return scores


def sort_fused(scores: dict[int, float]) -> list[int]:
    return sorted(scores, key=lambda index: (-scores[index], index))


def cosine(query: list[float], vectors: list[list[float]]) -> list[float]:
    qnorm = math.sqrt(sum(value * value for value in query))
    return [
        sum(a * b for a, b in zip(query, row, strict=True)) /
        max(qnorm * math.sqrt(sum(value * value for value in row)), 1e-9) for row in vectors
    ]


def bounded(ranking: list[int], texts: list[str], k=8, char_budget=4000) -> list[int]:
    result = []
    for item in ranking:
        if len(result) >= k:
            break
        if len(texts[item]) <= char_budget:
            result.append(item)
            char_budget -= len(texts[item])
    return result


def investigate(
    store: Store, question: str, method: str = "graph", *, valid=None, recorded=None,
    k: int = 8, generate=False,
) -> dict:
    if method not in METHODS or not 1 <= k <= 20 or not 1 <= len(question.strip()) <= 500:
        raise ValueError("Invalid method, question or evidence budget")
    started = perf_counter()
    graph = store.graph(valid, recorded)
    chunks = store.chunks(recorded)
    # Exclude paragraphs that contain claims outside the selected temporal view.
    timeline = store.graph(valid, recorded, history=True)
    excluded = {(edge["version_id"], edge["start"]) for edge in timeline["edges"]
                if edge["status"] not in ("active", "conflict")}
    chunks = [row for row in chunks if (row["version_id"], row["start"]) not in excluded]
    text = [row["text"] for row in chunks]
    lexical = Lexical([row["title"] + " " + row["text"] for row in chunks])
    bm = lexical.scores(question)
    bm_rank = rank(bm)
    dense = []
    if method in ("dense", "hybrid", "graph-hybrid") and text:
        vectors = []
        for start in range(0, len(text), 64):
            vectors.extend(models.embed(text[start:start + 64]))
        dense = cosine(models.embed([question], query=True, unload=generate)[0], vectors)
    normalized = " " + normalize(question) + " "
    node_ids = {row["id"] for row in graph["nodes"] if f" {normalize(row['name'])} " in normalized}
    for edge in graph["edges"]:
        for side in ("from", "to"):
            if f" {normalize(edge[f'{side}_mention'])} " in normalized:
                node_ids.add(edge[f"{side}_id"])
    candidates = paths(graph["edges"], sorted(node_ids))
    requested = set()
    if set(tokens(question)) & {"where", "region", "regions", "location"}:
        requested.add("RUNS_IN")
    if set(tokens(question)) & {"depends", "dependency", "dependencies"}:
        requested.add("DEPENDS_ON")
    if set(tokens(question)) & {"owner", "owns", "owned"}:
        requested.add("OWNS")
    path_score = {}
    index = {(row["version_id"], row["start"]): i for i, row in enumerate(chunks)}
    for path in candidates:
        matched = requested & {edge["predicate"] for edge in path}
        path_bonus = 0.9 * len(matched)
        for edge in path:
            item = index.get((edge["version_id"], edge["start"]))
            if item is not None:
                path_score[item] = max(path_score.get(item, 0), 2 / len(path) + bm[item] / 10 + path_bonus)
    graph_rank = sort_fused(path_score)
    dense_rank = rank(dense)
    if method == "iterative" and bm_rank:
        base = set(tokens(question)) | STOP
        terms = Counter(word for item in bm_rank[:2] for word in tokens(text[item]) if word not in base)
        second = lexical.scores(question + " " + " ".join(word for word, _ in terms.most_common(5)))
        scores = fuse(bm_rank, rank(second))
    else:
        scores = {
            "bm25": dict(enumerate(bm)), "dense": dict(enumerate(dense)),
            "hybrid": fuse(bm_rank, dense_rank),
            "graph": path_score, "graph-hybrid": fuse(bm_rank, dense_rank, graph_rank),
            "iterative": {},
        }[method]
    selected = bounded(sort_fused(scores), text, k)
    evidence = [{**chunks[i], "score": round(scores[i], 6)} for i in selected]
    lookup = {(row["version_id"], row["start"]) for row in evidence}
    selected_paths = [[edge["id"] for edge in path] for path in candidates
                      if all((edge["version_id"], edge["start"]) in lookup for edge in path)]
    relevant_conflict = any(row["status"] == "conflict" and
                            (row["from_id"] in node_ids or row["to_id"] in node_ids)
                            for row in graph["edges"])
    result = {"question": question, "method": method, "evidence": evidence, "paths": selected_paths,
              "valid": graph["valid"], "recorded": graph["recorded"],
              "retrieval_ms": round((perf_counter() - started) * 1000, 3),
              "conflict": relevant_conflict, "truncated": graph["truncated"]}
    if generate:
        started = perf_counter()
        result["generation"] = (
            {"answer": None, "citations": [], "status": "conflict" if relevant_conflict else "truncated"}
            if relevant_conflict or graph["truncated"] else models.answer_question(
                question, {row["id"]: row["text"] for row in evidence}
            )
        )
        result["generation_ms"] = round((perf_counter() - started) * 1000, 3)
    return result
