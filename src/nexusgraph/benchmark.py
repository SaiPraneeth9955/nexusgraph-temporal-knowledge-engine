"""Candidate-restricted HotpotQA retrieval study with a frozen case manifest."""

import argparse
import hashlib
import json
import platform
import random
import statistics
from collections import defaultdict, deque
from pathlib import Path
from time import perf_counter
from urllib.request import urlopen

from . import models
from .retrieval import STOP, Lexical, bounded, cosine, fuse, rank, sort_fused, tokens

REVISION = "1908d6afbbead072334abe2965f91bd2709910ab"
CHECKSUM = "c20b638ca82b21d04fe12e14ff417ad05153d4d215a65de54497fca4e972f7c6"
URL = f"https://huggingface.co/datasets/hotpotqa/hotpot_qa/resolve/{REVISION}/distractor/validation-00000-of-00001.parquet"
EXPECTED_SIZE = 27_452_575
SEED = 6419
ARMS = ("bm25", "dense", "hybrid", "iterative", "graph", "graph-hybrid", "graph-no-rank")


def dump(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".part")
    partial.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    partial.replace(path)


def fetch(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".download")
    with urlopen(URL, timeout=40) as response, partial.open("wb") as target:
        remaining = EXPECTED_SIZE + 1
        while remaining and (data := response.read(min(remaining, 64 * 1024))):
            target.write(data)
            remaining -= len(data)
    verify(partial)
    partial.replace(path)


def verify(path: Path):
    with path.open("rb") as source:
        value = hashlib.file_digest(source, "sha256").hexdigest()
    if value != CHECKSUM:
        raise ValueError(f"HotpotQA checksum mismatch: {value}")


def rows(path: Path):
    import duckdb

    verify(path)
    with duckdb.connect() as db:
        result = db.read_parquet(str(path))
        names = result.columns
        return [dict(zip(names, row, strict=True)) for row in result.fetchall()]


def support(row: dict) -> list[tuple[str, int]]:
    return list(zip(row["supporting_facts"]["title"], row["supporting_facts"]["sent_id"], strict=True))


def normalized_title(title: str) -> str:
    return " ".join(tokens(title))


def identity(value: str) -> str:
    return hashlib.sha256(f"{SEED}:{value}".encode()).hexdigest()


def freeze(data: list[dict]) -> dict:
    ordered = sorted(data, key=lambda row: identity(row["id"]))
    development, holdout = [], []
    dev_titles = set()
    selected_questions = set()
    title_groups = set()
    dev_questions = []
    for row in ordered:
        question = frozenset(tokens(row["question"]))
        titles = tuple(sorted(map(normalized_title, row["context"]["title"])))
        if question in selected_questions or titles in title_groups:
            continue
        if len(development) < 48:
            development.append(row)
            dev_titles.update(titles)
            dev_questions.append(question)
        else:
            if dev_titles.intersection(titles) or any(
                len(other & question) / max(len(other | question), 1) >= .8 for other in dev_questions
            ):
                continue
            holdout.append(row)
        selected_questions.add(question)
        title_groups.add(titles)
        if len(holdout) == 384:
            break
    if len(development) != 48 or len(holdout) != 384:
        raise ValueError("Insufficient cases for frozen cohort")
    labels = [(row["id"], row["answer"], support(row)) for row in development + holdout]
    return {"dataset": "HotpotQA distractor validation", "sha256": CHECKSUM, "revision": REVISION,
            "seed": SEED, "population": len(data), "labels_sha256": hashlib.sha256(
                json.dumps(labels, ensure_ascii=False, separators=(",", ":")).encode()
            ).hexdigest(), "development": [row["id"] for row in development],
            "holdout": [row["id"] for row in holdout]}


def sentence_metrics(predicted, expected) -> dict:
    chosen, gold = set(predicted), set(expected)
    hits = len(gold & chosen)
    precision, recall = hits / max(len(chosen), 1), hits / max(len(gold), 1)
    return {"precision": precision, "recall": recall,
            "f1": 2 * precision * recall / (precision + recall) if hits else 0,
            "complete": int(bool(gold) and gold <= chosen),
            "mrr": next((1 / i for i, item in enumerate(predicted, 1) if item in gold), 0)}


def evidence_graph(titles, keys, texts):
    adjacency = defaultdict(dict)
    for i, ((origin, _), text) in enumerate(zip(keys, texts, strict=True)):
        phrase = " " + " ".join(tokens(text)) + " "
        for target in titles:
            clean_title = normalized_title(target)
            if target != origin and len(clean_title) >= 4 and f" {clean_title} " in phrase:
                adjacency[origin].setdefault(target, i)
                adjacency[target].setdefault(origin, i)
    return adjacency


def graph_order(roots, adjacency, keys, bm, *, ranked=True):
    queue = deque((root, 0) for root in roots)
    levels = dict.fromkeys(roots, 0)
    bridges = {}
    while queue:
        title, depth = queue.popleft()
        if depth >= 2:
            continue
        for other, index in sorted(adjacency[title].items())[:12]:
            bridges[index] = min(bridges.get(index, depth), depth)
            if other not in levels:
                levels[other] = depth + 1
                queue.append((other, depth + 1))
    scores = {}
    for i, (title, _) in enumerate(keys):
        distance = levels.get(title)
        if distance is not None:
            scores[i] = (bm[i] + 1.2 / (1 + distance) + (1.4 if i in bridges else 0)
                         if ranked else -distance)
    return sort_fused(scores)


def rank_case(row: dict, query_vector: list[float], *, vector_cache: dict, selected_passages=None) -> dict:
    started = perf_counter()
    titles, paragraphs = row["context"]["title"], row["context"]["sentences"]
    blocks = [(title, sentence_id, text.strip())
              for title, sentences in zip(titles, paragraphs, strict=True)
              for sentence_id, text in enumerate(sentences) if text.strip()]
    keys = [(title, sentence) for title, sentence, _ in blocks]
    texts = [text for _, _, text in blocks]
    extended = [f"{title}: {text}" for title, _, text in blocks]
    query = row["question"]
    lexical = Lexical(extended)
    bm = lexical.scores(query)
    bm_order = rank(bm)
    timings = {"bm25_rank_ms": (perf_counter() - started) * 1000}
    graph_start = perf_counter()
    title_scores = Lexical(titles).scores(query)
    roots = [titles[i] for i in rank(title_scores)[:3] if title_scores[i] > 0]
    if not roots and bm_order and bm[bm_order[0]] > 0:
        roots = [keys[bm_order[0]][0]]
    adjacency = evidence_graph(titles, keys, texts)
    graph_rank = graph_order(roots, adjacency, keys, bm)
    unranked = graph_order(roots, adjacency, keys, bm, ranked=False)
    timings["graph_build_rank_ms"] = (perf_counter() - graph_start) * 1000
    iterative_start = perf_counter()
    qwords = set(tokens(query)) | STOP
    top_titles = {keys[i][0] for i in bm_order[:2]}
    bridge = next((
        title for i in bm_order[:4] for title in titles
        if title not in top_titles and f" {normalized_title(title)} " in f" {' '.join(tokens(texts[i]))} "
    ), "")
    if not bridge:
        bridge = " ".join(dict.fromkeys(
            word for i in bm_order[:2] for word in tokens(texts[i]) if word not in qwords
        )).split()[:6]
        bridge = " ".join(bridge)
    expanded = rank(lexical.scores(f"{query} {bridge}"))
    iterative = sort_fused(fuse(bm_order, expanded))
    timings["iterative_extra_rank_ms"] = (perf_counter() - iterative_start) * 1000
    orders = {"bm25": bm_order, "iterative": iterative, "graph": graph_rank, "graph-no-rank": unranked}
    failure = None
    if query_vector:
        encode = list(dict.fromkeys(text for text in extended if text not in vector_cache))
        try:
            dense_started = perf_counter()
            for start in range(0, len(encode), 64):
                batch = encode[start:start + 64]
                vector_cache.update(zip(batch, models.embed(batch), strict=True))
            timings["embedding_miss_ms"] = (perf_counter() - dense_started) * 1000
            timings["embedded_sentences"] = len(encode)
            dense_started = perf_counter()
            dense_order = rank(cosine(query_vector, [vector_cache[text] for text in extended]))
            timings["dense_rank_ms"] = (perf_counter() - dense_started) * 1000
            orders.update({"dense": dense_order, "hybrid": sort_fused(fuse(bm_order, dense_order)),
                           "graph-hybrid": sort_fused(fuse(bm_order, dense_order, graph_rank))})
        except models.ModelError as exc:
            failure = str(exc)
    else:
        failure = "Model embedding unavailable"
    expected = support(row)
    methods = {}
    for method in ARMS:
        indices = bounded(orders.get(method, []), extended)
        if selected_passages is not None:
            selected_passages[method] = [(keys[i], extended[i]) for i in indices]
        found = [keys[i] for i in indices]
        methods[method] = {
            **sentence_metrics(found, expected),
            "sentences": len(found), "failure": failure if method not in orders else None,
        }
    return {"id": row["id"], "type": row["type"], "level": row["level"], "methods": methods,
            "group": hashlib.sha256(normalized_title(sorted(expected)[0][0]).encode()).hexdigest()[:16],
            "candidate_sentences": len(texts), "timings": timings}


def summarize(results: list[dict]) -> dict:
    summary = {}
    for method in ARMS:
        scores = [result["methods"][method] for result in results]
        summary[method] = {metric: statistics.mean(row[metric] for row in scores)
                           for metric in ("precision", "recall", "f1", "complete", "mrr", "sentences")}
        summary[method]["failures"] = sum(bool(row["failure"]) for row in scores)
        summary[method]["by_type"] = {
            kind: statistics.mean(result["methods"][method]["complete"] for result in results
                                  if result["type"] == kind) for kind in sorted({r["type"] for r in results})
        }
    groups = defaultdict(list)
    for row in results:
        arms = row["methods"]
        groups[row["group"]].append(arms["graph-hybrid"]["complete"] - arms["iterative"]["complete"])
    generator = random.Random(SEED)
    clusters = list(groups.values())
    estimates = sorted(statistics.mean(value for cluster in generator.choices(clusters, k=len(clusters))
                                       for value in cluster) for _ in range(2000))
    return {"n": len(results), "methods": summary, "graph_hybrid_minus_iterative": {
        "difference": statistics.mean(value for cluster in clusters for value in cluster),
        "source_groups": len(clusters), "bootstrap_draws": 2000, "ci95": [estimates[50], estimates[1949]],
    }, "median_stage_ms": {
        key: statistics.median(row["timings"][key] for row in results if key in row["timings"])
        for key in results[0]["timings"] if key.endswith("_ms")
    }}


def run(data: list[dict], manifest: dict, output: Path, checkpoint: Path, *, split="holdout"):
    if manifest != freeze(data):
        raise ValueError("Frozen cohort does not match dataset and protocol")
    selected = set(manifest[split])
    cases = sorted((row for row in data if row["id"] in selected), key=lambda row: identity(row["id"]))
    checkpoint.parent.mkdir(parents=True, exist_ok=True)
    results = []
    cache = {}
    # The checkpoint keeps per-case measurements if a run is interrupted.
    with checkpoint.open("w", encoding="utf-8") as log:
        for start in range(0, len(cases), 16):
            batch = cases[start:start + 16]
            try:
                queries = models.embed([row["question"] for row in batch], query=True)
            except models.ModelError:
                queries = [[] for _ in batch]
            for row, vector in zip(batch, queries, strict=True):
                result = rank_case(row, vector, vector_cache=cache)
                results.append(result)
                log.write(json.dumps(result) + "\n")
                log.flush()
            if len(cache) > 10_000:
                cache.clear()
            print(f"{split}: {len(results)}/{len(cases)}", flush=True)
    dump(output, {"cohort": split, "dataset_revision": REVISION, "dataset_sha256": CHECKSUM,
                  "model": models.EMBEDDING, "platform": platform.platform(),
                  "summary": summarize(results), "cases": results})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["fetch", "freeze", "run"])
    parser.add_argument("--dataset", type=Path, default=Path(".local/hotpot.parquet"))
    parser.add_argument("--manifest", type=Path, default=Path("evidence/hotpot-cohort.json"))
    parser.add_argument("--output", type=Path, default=Path("evidence/hotpot-retrieval.json"))
    parser.add_argument("--split", choices=["development", "holdout"], default="holdout")
    args = parser.parse_args()
    if args.action == "fetch":
        fetch(args.dataset)
    elif args.action == "freeze":
        if args.manifest.exists():
            parser.error("Frozen manifest already exists")
        dump(args.manifest, freeze(rows(args.dataset)))
    else:
        run(rows(args.dataset), json.loads(args.manifest.read_text(encoding="utf-8")),
            args.output, Path(f".local/hotpot-{args.split}.jsonl"), split=args.split)


if __name__ == "__main__":
    main()
