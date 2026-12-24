"""Command-line access to the engine and reproducibility workflows."""

import argparse
import json
from pathlib import Path

from .demo import build_snapshot, seed
from .models import ModelError
from .retrieval import METHODS, investigate
from .store import MAX_BYTES, Store, today


def main():
    parser = argparse.ArgumentParser(prog="nexusgraph")
    parser.add_argument("--db", type=Path, default=Path(".local/nexusgraph.sqlite"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("seed")
    ingestion = commands.add_parser("ingest")
    ingestion.add_argument("file", type=Path)
    ingestion.add_argument("--id", required=True)
    ingestion.add_argument("--title")
    ingestion.add_argument("--source", default="local")
    ingestion.add_argument("--recorded", default=today())
    removal = commands.add_parser("remove")
    removal.add_argument("id")
    removal.add_argument("--recorded", default=today())
    graph = commands.add_parser("graph")
    graph.add_argument("--valid")
    graph.add_argument("--recorded")
    graph.add_argument("--history", action="store_true")
    query = commands.add_parser("query")
    query.add_argument("question")
    query.add_argument("--method", choices=METHODS, default="graph")
    query.add_argument("--valid")
    query.add_argument("--recorded")
    query.add_argument("--generate", action="store_true")
    export = commands.add_parser("export")
    export.add_argument("--output", type=Path, default=Path("web/snapshot.json"))
    export.add_argument("--results", type=Path, default=Path("evidence/meridian.json"))
    correction = commands.add_parser("resolve")
    correction.add_argument("mention")
    correction.add_argument("canonical", nargs="?")
    serve = commands.add_parser("serve")
    serve.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    try:
        if args.command == "export":
            package = build_snapshot(args.output, args.results)
            result = {"export": str(args.output), "entities": len(package["graph"]["nodes"])}
        else:
            args.db.parent.mkdir(parents=True, exist_ok=True)
            if args.command == "seed":
                result = {"versions": len(seed(args.db).documents())}
            else:
                store = Store(args.db)
                if args.command == "ingest":
                    if args.file.suffix.casefold() not in (".md", ".txt") or not args.file.is_file():
                        raise ValueError("Choose a Markdown or plain-text file")
                    with args.file.open("rb") as source:
                        raw = source.read(MAX_BYTES + 1)
                    if len(raw) > MAX_BYTES:
                        raise ValueError("File exceeds ingestion limit")
                    result = store.ingest(args.id, args.title or args.file.stem,
                                          raw.decode("utf-8-sig"), args.recorded, args.source)
                elif args.command == "remove":
                    result = store.ingest(args.id, args.id, "", args.recorded, deleted=True)
                elif args.command == "graph":
                    result = store.graph(args.valid, args.recorded, history=args.history)
                elif args.command == "resolve":
                    result = {"entity": store.correct(args.mention, args.canonical)}
                elif args.command == "serve":
                    import uvicorn

                    from .api import create_app

                    uvicorn.run(create_app(args.db), host="127.0.0.1", port=args.port)
                    return
                else:
                    result = investigate(store, args.question, args.method, valid=args.valid,
                                         recorded=args.recorded, generate=args.generate)
        print(json.dumps(result, indent=2, ensure_ascii=True))
    except (ValueError, OSError, ModelError) as error:
        parser.exit(2, json.dumps({"error": type(error).__name__, "message": str(error)}) + "\n")


if __name__ == "__main__":
    main()
