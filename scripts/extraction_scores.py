"""Score entity surfaces and relation triples against fictional reference annotations."""

from pathlib import Path

from nexusgraph.demo import CORPUS, read_json, write_json
from nexusgraph.extraction import extract

KINDS = {
    "OWNS": ("Team", "Service"), "DEPENDS_ON": ("Service", "Service"),
    "RUNS_IN": ("Service", "Region"), "LEADS": ("Person", "Team"),
    "DOCUMENTS": ("Document", "Service"), "RETRACTS_OWNERSHIP": ("Team", "Service"),
    "SUPPORTS": ("Team", "Service"),
}


def metrics(gold, selected):
    tp, fp, fn = len(gold & selected), len(selected - gold), len(gold - selected)
    precision = tp / max(tp + fp, 1)
    recall = tp / max(tp + fn, 1)
    return {"tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall,
            "f1": 2 * precision * recall / (precision + recall) if tp else 0}


def run():
    gold_relation, gold_entity = set(), set()
    actual = {method: {"relation": set(), "entity": set()}
              for method in ("deterministic", "assisted")}
    reference = read_json(CORPUS / "claim-reference.json")
    data = read_json(Path("evidence/local-model.json"))
    passages = {row["source"]: row for row in data["extraction"]}
    counts = {"assisted_document_errors": 0, "model_rejected_lines": 0, "model_proposed_lines": 0}
    for filename, relations in reference.items():
        text = (CORPUS / filename).read_text(encoding="utf-8")
        expected = passages[filename]
        trace = expected["model_trace"]
        counts["assisted_document_errors"] += "error" in trace
        counts["model_rejected_lines"] += trace.get("rejected", 0)
        counts["model_proposed_lines"] += trace.get("proposed", 0)
        for subject, predicate, object_ in relations:
            gold_relation.add((filename, subject, predicate, object_))
            for term, kind in zip((subject, object_), KINDS[predicate], strict=True):
                gold_entity.add((filename, term, kind))
        for claim in extract(text):
            line = text.count("\n", 0, claim.start) + 1
            for method, sets in actual.items():
                if line not in expected[method]:
                    continue
                sets["relation"].add((filename, claim.subject.name, claim.predicate, claim.object.name))
                for term in (claim.subject, claim.object):
                    sets["entity"].add((filename, term.name, term.kind))
    evaluation = read_json(Path("evidence/meridian.json"))
    pairs = evaluation["resolution"]
    positives = {i for i, row in enumerate(pairs) if row["same"]}
    write_json(Path("evidence/extraction-and-resolution.json"), {
        "dataset": "fictional Meridian Systems",
        "extraction": {method: {"entity": metrics(gold_entity, values["entity"]),
                                "relation": metrics(gold_relation, values["relation"])}
                       for method, values in actual.items()},
        "model_selection": counts,
        "resolution": {method: metrics(positives, {i for i,row in enumerate(pairs) if row[method]})
                       for method in ("exact", "typed_alias")},
    })


if __name__ == "__main__":
    run()
