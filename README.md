# NexusGraph

**Temporal knowledge graph and multi-hop evidence workbench.** Turn versioned documents into inspectable claims, recover the knowledge visible at a historical date, and measure when graph retrieval adds evidence beyond conventional text search.

[Open the workbench](https://saipraneeth9955.github.io/nexusgraph-temporal-knowledge-engine/) · [Watch the captioned demonstration](docs/demo/nexusgraph.mp4) · [Read the five-slide briefing](docs/demo/briefing.pdf) · [Verification workflow](.github/workflows/verify.yml)

![Knowledge Explorer showing the Meridian Systems investigation and its source inspector](docs/screenshots/explorer.png)

## Contents

- [What NexusGraph does](#what-nexusgraph-does)
- [Measured results](#measured-results)
- [Workspaces and screenshots](#workspaces-and-screenshots)
- [Architecture and engineering decisions](#architecture-and-engineering-decisions)
- [Install and run](#install-and-run)
- [SDK, CLI and API](#sdk-cli-and-api)
- [Data, models and methods](#data-models-and-methods)
- [Reproduce the evidence](#reproduce-the-evidence)
- [Performance, accessibility and security](#performance-accessibility-and-security)
- [Troubleshooting and limitations](#troubleshooting-and-limitations)
- [Documentation and contribution](#documentation-and-contribution)

## What NexusGraph does

A service investigation often crosses several revisions and sources. A current ownership record cannot answer who was known to own a service earlier, and a passage with one supporting fact may omit the relationship that connects it to an answer. NexusGraph uses a local property graph to make both issues inspectable.

- Persist immutable document versions, content fingerprints, source mentions and original evidence spans.
- Establish typed identities with normalized exact matching and unambiguous alias rules. Review or reverse a merge without discarding its source mention.
- Query two independent dates, detect competing owners, and replay a late correction or retraction.
- Rank bounded evidence through lexical, dense, iterative and graph retrieval. Display exact evidence paths and original text.
- Run a local Ollama generator with structured responses, exact-quote validation and explicit failure outcomes. The Pages workbench presents saved evidence from the fictional corpus and public benchmark measurements.

## Measured results

HotpotQA distractor validation supplies a candidate set for each question. The results below measure supporting-sentence retrieval on 384 held-out questions using at most eight sentences and 4,000 evidence characters per method. [Cohort](evidence/hotpot-cohort.json) · [Case measurements](evidence/hotpot-retrieval.json) · [Development cohort measurements](evidence/hotpot-development.json)

| Method | Complete chain | Support precision | Support recall | Support F1 | MRR |
| --- | ---: | ---: | ---: | ---: | ---: |
| BM25 | 57.6% | 24.3% | 80.8% | 36.9% | 0.842 |
| Dense Nomic | 66.4% | 25.6% | 84.5% | 38.7% | 0.908 |
| Lexical + dense | 69.8% | 26.1% | 86.6% | 39.6% | 0.913 |
| Iterative text | 64.1% | 25.1% | 83.5% | 38.1% | 0.847 |
| Graph traversal | 59.4% | 26.0% | 77.1% | 37.8% | 0.791 |
| Graph + text | 70.3% | 25.4% | 84.1% | 38.4% | 0.833 |
| Graph without path ranking | 38.8% | 20.5% | 59.3% | 29.6% | 0.477 |

Graph plus text gained **6.25 percentage points** in complete-chain coverage over iterative text. The paired source-keyed 95% bootstrap interval was **1.56 to 11.20 points**. The exploratory comparison with lexical plus dense yielded **0.52 points** with an interval of **−3.65 to 4.95 points**. Lexical plus dense had higher support recall and F1. Graph-only ranking lagged iterative text on complete chains. These results support using graph paths for inspectability and leave the marginal retrieval improvement over the strongest measured text baseline uncertain. [Primary results](evidence/hotpot-retrieval.json) · [Exploratory diagnostics](evidence/hotpot-diagnostics.json)

![Complete evidence-chain coverage from the measured HotpotQA comparison](docs/screenshots/retrieval-chart.png)

The original Meridian Systems fixture matched all **6 temporal reference cases**, including the transfer boundary, late record, unresolved conflict and retroactive correction. Every exported assertion resolved to its original span. [Fictional verification](evidence/meridian.json)

### Local answer generation

On a frozen 48-question HotpotQA subset, Qwen3 4B with graph-plus-text retrieval achieved 35.4% answer exact match and 44.1% token F1. Lexical plus dense achieved 27.1% exact match and 38.8% token F1. Citation F1 was 39.3% and 40.3%, respectively. Joint exact match was 2.1% and 6.3%. The graph arm returned 29 span-valid answers, 12 abstentions, 6 invalid outputs and 1 model error. The lexical-dense arm returned 29 span-valid answers, 9 abstentions, 9 invalid outputs and 1 model error. This exploratory sample is small, and extractive validation limits yes/no answers. [Frozen subset](evidence/hotpot-answer-cohort.json) · [Answer and citation results](evidence/hotpot-answers.json)

### Fictional extraction and resolution

Both the deterministic and Qwen-assisted pipelines recovered all 51 labeled entity surfaces and 34 labeled relationships under the typed source grammar. The model proposed 52 lines and the validator rejected 18 of them. Typed aliases recovered all six positive pairs with zero false merges among the six negative pairs. Normalized exact matching alone recovered none of the positive alias pairs. These fixtures target specific correctness behaviors, with more diverse extraction and resolution needed before generalizing their scores. [Extraction and resolution measurements](evidence/extraction-and-resolution.json) · [Local model traces](evidence/local-model.json)

The structured preflight exposed a grounding limitation. Qwen3 returned the correct answer in one fictional multi-hop case but cited only one of the two reference assertions. Qwen2.5-Coder cited both assertions for the answerable cases and also gave an unsupported answer on the unanswerable case. The earlier unconstrained run and its failures are preserved. [Schema-constrained trace](evidence/local-model.json) · [Unconstrained trace](evidence/local-model-unconstrained.json)

The final local CLI run answered **West Basin** and cited both directed links for the typed dependency-to-region question. The same question exposed an incorrect but exact-span answer during development. The production graph check now requires both source IDs and verifies the answer against the path endpoint. [Live regression evidence](evidence/live-dependency-query.json)

## Workspaces and screenshots

| Workspace | Workflow | Capture |
| --- | --- | --- |
| Knowledge Explorer | Search an entity, filter relations, expand the neighborhood, pan, zoom, switch to a list, then inspect evidence. | [Explorer](docs/screenshots/explorer.png) |
| Reasoning Desk | Inspect a question, supporting passages and graph chain. The local mode can also request a model answer. | [Reasoning](docs/screenshots/reasoning.png) · [Highlighted path](docs/screenshots/path.png) |
| Temporal Atlas | Move valid and recorded dates independently. Open a disputed claim and follow it through the retraction. | [Atlas](docs/screenshots/temporal.png) · [Conflict](docs/screenshots/conflict.png) · [Correction](docs/screenshots/correction.png) |
| Extraction Studio | Compare source mentions, canonical relationships, decisions and span offsets. | [Extraction](docs/screenshots/extraction.png) |
| Corpus Registry | Inspect document versions, original body and fingerprint. | [Corpus](docs/screenshots/corpus.png) |
| Retrieval Lab | Compare ranked passages from the same question. | [Retrieval](docs/screenshots/retrieval.png) |
| Evaluation Bench | Compare public retrieval outcomes and open individual fictional temporal cases. | [Evaluation](docs/screenshots/evaluation.png) |

The opening investigation follows fictional service Beacon Gateway. View its current owner, switch to a July recorded date to surface the ownership dispute, then advance to the August correction. Open Reasoning Desk to trace Signal Relay through Harbor Store to its operating region.

## Architecture and engineering decisions

```mermaid
flowchart LR
  CLI[CLI / local API] --> Ingest[Version-aware ingestion]
  Ingest --> Extract[Typed assertions and resolution]
  Extract --> Store[(SQLite versions, mentions and evidence)]
  Store --> Query[As-of snapshot and bounded traversal]
  Query --> Rank[Evidence ranking and path selection]
  Rank --> Model[Optional Ollama generation]
  Rank --> UI[Investigation workbench]
  Model --> UI
  Store --> Export[Saved evidence export]
  Export --> UI
```

SQLite keeps the backend deployable as a single local process. Neo4j would provide dedicated graph operations at the cost of an additional service and memory budget. FastAPI validates request shapes and exposes OpenAPI. The frontend uses native ES modules, semantic HTML and a bounded Canvas graph with a synchronized table view. DuckDB reads the pinned Parquet benchmark in the optional benchmark environment. [Schema, data flow, sequence and temporal semantics](docs/architecture.md) · [Primary sources and design references](docs/research.md)

| Path | Responsibility |
| --- | --- |
| `src/nexusgraph/` | Ingestion, graph, API, retrieval, models, benchmark runner |
| `data/meridian/` | Original corpus, source manifest and frozen fictional references |
| `web/` | Static workbench, assets and exported evidence |
| `evidence/` | Frozen cohort manifests, result rows and resource evidence |
| `tests/` | Backend, evidence and browser verification |
| `scripts/` | Experiment, media and verification commands |
| `docs/` | Architecture, research, methods, screenshots and media |

## Install and run

The measured workstation is Windows with a Ryzen 7 6800H, 16 GB RAM and RTX 3050 Laptop GPU with 4 GB VRAM. The static workbench and CPU tests require no model or GPU. Local inference requires an Ollama install and sufficient RAM or VRAM for the selected quantization.

```powershell
git clone https://github.com/SaiPraneeth9955/nexusgraph-temporal-knowledge-engine.git
cd nexusgraph-temporal-knowledge-engine
uv python install 3.12
uv sync --locked --extra benchmark
npm ci
uv run nexusgraph seed
uv run nexusgraph serve
```

Open [local workbench](http://127.0.0.1:8000/) and select **Use local runtime**. Start Ollama and install model weights before using dense retrieval or generation. Existing local tags can be reused.

```powershell
ollama pull nomic-embed-text
ollama pull qwen3:4b
```

### Configuration

| Setting | Default and effect |
| --- | --- |
| `--db` | `.local/nexusgraph.sqlite`, place before the CLI subcommand |
| `--port` | Loopback HTTP port 8000 |
| `--valid`, `--recorded` | ISO day; queries default to the current UTC day |
| `--method` | `graph`, with `bm25`, `dense`, `hybrid`, `iterative`, and `graph-hybrid` available |
| `NEXUSGRAPH_MODEL` | `qwen3:4b` generator on `http://127.0.0.1:11434` |
| `NEXUSGRAPH_WEB_URL` | Optional workbench origin used by browser verification and capture |
| `NEXUSGRAPH_BROWSER` | Chrome by default in local browser verification; Chromium available in CI |

## SDK, CLI and API

Typed statements are written as ordinary text lines with explicit entity types. A source may contain other prose around those statements. Supported entity types and predicates live in [the extractor](src/nexusgraph/extraction.py).

```text
Edge Reliability [Team] owns Beacon Gateway [Service] from 2025-04-01.
```

```python
from pathlib import Path
from nexusgraph.demo import seed
from nexusgraph.retrieval import investigate

store = seed(Path("investigation.sqlite"))
result = investigate(
    store,
    "Where does the storage service that Signal Relay depends on run?",
    valid="2025-08-20",
    recorded="2025-08-20",
)
for passage in result["evidence"]:
    print(passage["title"], passage["text"])
```

```powershell
uv run nexusgraph ingest ./data/meridian/routing-2025-02-20.md --id routing --recorded 2025-02-20
uv run nexusgraph graph --valid 2025-07-19 --recorded 2025-07-19 --history
uv run nexusgraph query "Where does the storage service that Signal Relay depends on run?" --method graph --valid 2025-08-20 --recorded 2025-08-20 --generate
uv run nexusgraph export
```

Use a fresh database when experimenting with revisions. The `remove` command records a tombstone on its specified day. The `resolve` command records a manual canonical correction for a mention ID. Omit its canonical argument to reverse the latest recorded move.

The local runtime serves [interactive API documentation](http://127.0.0.1:8000/docs) and [OpenAPI JSON](http://127.0.0.1:8000/openapi.json). Main endpoints are `GET /api/graph`, `GET /api/documents`, `GET /api/documents/{version}`, `POST /api/documents`, and `POST /api/query`.

```http
POST /api/query
Content-Type: application/json

{"question":"Who owns Beacon Gateway?","method":"graph","valid":"2025-07-19","recorded":"2025-07-19","generate":true}
```

The fictional disputed snapshot returns a structured conflict outcome with evidence. Relevant response fields are shown here.

```json
{
  "method": "graph",
  "valid": "2025-07-19",
  "recorded": "2025-07-19",
  "conflict": true,
  "generation": {"answer": null, "citations": [], "status": "conflict"}
}
```

## Data, models and methods

- HotpotQA uses the pinned CC BY-SA 4.0 distractor validation artifact. Case IDs and metrics are published. Acquire the original candidate passages locally using the benchmark command. [Dataset card](docs/model-and-data.md)
- Meridian Systems is a deliberately compact fictional corpus. Its checked-in revisions and reference labels are independently inspectable. [Reference cases](data/meridian/reference.json)
- The baseline extractor uses a typed source grammar. The assisted extractor asks the local model to identify candidate assertion lines and checks candidates against the same source grammar and offsets. The assisted path trades flexibility for reproducible validation.
- The resolver matches normalized typed surface forms and curated aliases. It suggests fuzzy alternatives for review. Canonical corrections preserve mention identity and audit history.
- Retrieval uses BM25, cosine, reciprocal rank fusion, a second text search, and bounded title-mention graph retrieval for HotpotQA. The Meridian workbench instead traverses explicit typed assertions and date-filtered evidence.
- The retrieval outcome uses sentence precision, recall, F1, MRR and complete support coverage. Case selection precedes scoring. The principal paired analysis resamples source-keyed groups. The key can miss dependencies due to other shared titles.

[Research register](docs/research.md) · [Extraction and entity resolution architecture](docs/architecture.md) · [Frozen retrieval protocol](docs/protocol.md) · [Local answer protocol](docs/answer-protocol.md) · [Model cards and runtime digests](docs/model-and-data.md)

## Reproduce the evidence

```powershell
uv run --extra benchmark python -m nexusgraph.benchmark fetch
# The repository includes the frozen manifest. To rebuild it independently, use a new output path.
uv run --extra benchmark python -m nexusgraph.benchmark freeze --manifest .local/check-cohort.json
uv run --extra benchmark python -m nexusgraph.benchmark run --split development --output .local/dev-run.json
uv run --extra benchmark python -m nexusgraph.benchmark run --output .local/held-out-run.json
uv run --extra benchmark python scripts/evaluate_answers.py
uv run python scripts/model_preflight.py
uv run python scripts/extraction_scores.py
uv run python scripts/measure_resources.py
uv run python scripts/verify_evidence.py
```

```powershell
uv run ruff check .
uv run pytest -q
npm run build
npm test
npx playwright install chromium
$env:NEXUSGRAPH_BROWSER = "chromium"
npm run test:browser
```

Run the local server before media capture. Set `NEXUSGRAPH_WEB_URL` to its origin, then run `npm run capture` and `node scripts/demo-video.mjs`. The renderer uses Remotion and FFmpeg. The media includes burned-in captions plus the editable [caption source](docs/demo/captions.json).

## Performance, accessibility and security

The [resource run](evidence/resources.json) measures repeated local fixture ingestion, CPU memory and warm queries. [Retrieval evidence](evidence/hotpot-retrieval.json) separates graph construction/ranking, BM25, iterative ranking, dense ranking and embedding misses. [Embedding diagnostics](evidence/hotpot-diagnostics.json) derive throughput from actual newly embedded sentences and observed elapsed model calls. The GPU readings in the model evidence are total device memory while the run was active. They include workstation overhead.

The optional EvalForge adapter uses the pinned upstream SDK and blocked removal of graph path ranking on the measured cohort. [Gate evidence](evidence/evalforge-ranking-gate.json)

The browser suite exercises pointer graph movement, keyboard selection, evidence navigation, historical controls, export, reflow at all requested viewports and axe in the primary workspaces. The [Chrome capture evidence](evidence/chrome-capture.json) records viewport dimensions and an interaction timing proxy. [Detailed verification](docs/verification.md)

The API is single-user and loopback-bound. It uses parameterized SQL, input sizing, strict request models and an exact-span evidence contract. The workbench escapes source content. [Threat boundary](docs/security.md)

## Troubleshooting and limitations

- A generator request can return a local model error if Ollama is unavailable. Check `ollama list`, start the service and verify the model digests. The saved workbench remains usable on its own.
- A date can hide all relevant assertions. Check both dates and switch to assertion history to see undated or superseded evidence.
- A revised source can reuse exact derived spans while producing a distinct version. Choose explicit recorded days when replaying version history.
- Availability of historical claims depends on recorded data. The fixture evaluates day-resolution temporal reasoning under controlled, documented claims.
- The graph is bounded and query-time views are limited in size. Heavy corpora would benefit from persistent search indexes, label-aware benchmark sets and batched extraction.
- The public benchmark measured the provided candidate articles. A full-corpus evaluation, semantic citation review and an expanded temporal dataset are follow-up work.
- Sparse title links can miss implicit bridges. Strong lexical plus dense retrieval remains competitive on the observed benchmark.

## Documentation and contribution

[Architecture and schema](docs/architecture.md) · [Research](docs/research.md) · [Dataset and model cards](docs/model-and-data.md) · [Verification](docs/verification.md) · [Threat model](docs/security.md) · [Interview guide and résumé bullets](docs/interview.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
