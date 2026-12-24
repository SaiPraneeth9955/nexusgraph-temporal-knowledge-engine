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


def dependency_region_chain(question: str, edges: list[dict], evidence: list[dict]) -> tuple[bool, tuple[dict, dict, str] | None]:
    """Recognize a typed dependency-to-region question and verify its directed chain."""
    match = re.search(r"\b(?:where|which region)\b.*\bthat\s+(.+?)\s+depends on\b", question, re.I)
    if not match:
        return False, None
    anchor = normalize(match.group(1))
    located = {(row["version_id"], row["start"]): row for row in evidence}
    dependencies = [
        row for row in edges if row["status"] == "active" and row["predicate"] == "DEPENDS_ON"
        and anchor in {normalize(row["from_name"]), normalize(row["from_mention"])}
    ]
    candidates = [
        (first, second) for first in dependencies for second in edges
        if second["status"] == "active" and second["predicate"] == "RUNS_IN"
        and first["to_id"] == second["from_id"]
    ]
    targets = {second["to_id"] for _, second in candidates}
    candidates = [pair for pair in candidates
                  if all((row["version_id"], row["start"]) in located for row in pair)]
    if len(targets) != 1 or not candidates:
        return True, None
    first, second = min(candidates, key=lambda pair: (pair[0]["id"], pair[1]["id"]))
    chain = [located[(row["version_id"], row["start"])] for row in (first, second)]
    return True, (*chain, second["to_name"])


def generate_answer(question: str, method: str, graph: dict, evidence: list[dict], conflict: bool) -> dict:
    def abstain(status):
        return {"answer": None, "citations": [], "status": status}

    if conflict or graph["truncated"]:
        return abstain("conflict" if conflict else "truncated")
    requires_chain, chain = dependency_region_chain(question, graph["edges"], evidence) if (
        method in ("graph", "graph-hybrid")
    ) else (False, None)
    if requires_chain and not chain:
        return abstain("insufficient chain")
    if not requires_chain:
        return models.answer_question(question, {row["id"]: row["text"] for row in evidence})
    first, second, expected = chain
    chain_sources = {row["id"]: row["text"] for row in (first, second)}
    answer = models.answer_from_chain(question, chain_sources)
    if answer["status"] != "span-valid":
        return answer
    cited = {row["id"] for row in answer["citations"]}
    if not chain_sources.keys() <= cited or normalize(answer["answer"]) != normalize(expected):
        return abstain("unsupported chain")
    return answer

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
        result["generation"] = generate_answer(question, method, graph, evidence, relevant_conflict)
        result["generation_ms"] = round((perf_counter() - started) * 1000, 3)
    return result
