# NexusGraph

**Temporal knowledge graph and multi-hop evidence workbench.** Turn versioned documents into inspectable claims, recover the knowledge visible at a historical date, and measure when graph retrieval adds evidence beyond conventional text search.

[Open the workbench](https://saipraneeth9955.github.io/nexusgraph-temporal-knowledge-engine/) · [Watch the captioned demonstration](docs/demo/nexusgraph.mp4) · [Read the five-slide briefing](docs/demo/briefing.pdf) · [CI runs](https://github.com/SaiPraneeth9955/nexusgraph-temporal-knowledge-engine/actions/workflows/verify.yml) · [Pages deployments](https://github.com/SaiPraneeth9955/nexusgraph-temporal-knowledge-engine/actions/workflows/pages.yml)

![Knowledge Explorer showing the Meridian Systems investigation and its source inspector](docs/screenshots/explorer.png)

## Contents

- [Executive summary](#executive-summary) · [Engineering achievements](#engineering-achievements)
- [Measured results](#measured-results) · [Retrieval by question type](#retrieval-by-question-type) · [Local answer generation](#local-answer-generation) · [Fictional extraction and resolution](#fictional-extraction-and-resolution)
- [Workspaces and screenshots](#workspaces-and-screenshots) · [Knowledge Explorer](#knowledge-explorer) · [Reasoning Desk](#reasoning-desk) · [Temporal Atlas](#temporal-atlas) · [Extraction Studio](#extraction-studio) · [Corpus Registry](#corpus-registry) · [Retrieval Lab](#retrieval-lab) · [Evaluation Bench](#evaluation-bench)
- [System architecture](#system-architecture) · [Data flow](#data-flow) · [Graph schema](#graph-schema) · [Temporal semantics](#temporal-semantics) · [Execution sequence](#execution-sequence)
- [Engineering decisions](#engineering-decisions) · [Native JavaScript and Canvas](#native-javascript-and-canvas) · [Repository map](#repository-map)
- [Install and run](#install-and-run) · [Quick start](#quick-start) · [Configuration reference](#configuration-reference)
- [SDK, CLI and API](#sdk-cli-and-api) · [Python SDK](#python-sdk) · [CLI reference](#cli-reference) · [API examples](#api-examples)
- [Data and model provenance](#data-and-model-provenance) · [Extraction and entity resolution](#extraction-and-entity-resolution) · [Retrieval algorithms](#retrieval-algorithms) · [Evaluation and statistics](#evaluation-and-statistics)
- [Performance and resources](#performance-and-resources) · [Verification and security](#verification-and-security) · [Reproduce the evidence](#reproduce-the-evidence)
- [Troubleshooting](#troubleshooting) · [Limitations](#limitations) · [Prioritized roadmap](#prioritized-roadmap) · [Documentation and contribution](#documentation-and-contribution)

## Executive summary

An incident investigator asks which team owned a gateway in July. A correction recorded in August changes the answer for that same July date. NexusGraph keeps both source versions and lets the investigator replay either view. A second workflow follows a service dependency across documents to locate its operating region.

The public workbench replays the fictional Meridian Systems corpus and saved HotpotQA measurements. The local Python engine ingests text, queries SQLite and optionally calls Ollama. [Try the July dispute](https://saipraneeth9955.github.io/nexusgraph-temporal-knowledge-engine/#evaluation) · [Read the local runtime guide](#install-and-run)

The strongest measured text baseline recovered every supporting sentence on **268 of 384** questions. Adding graph retrieval raised that to **270 of 384**. The larger gain came against iterative text search, which recovered **246 of 384** complete sets. The evidence favors graph traversal for inspecting relationships, with uncertain marginal retrieval benefit over lexical plus dense search. [Per-case outcomes](evidence/hotpot-retrieval.json) · [Paired diagnostics](evidence/hotpot-diagnostics.json)

### Engineering achievements

- **Versioned evidence.** A document revision retains its content hash, acquisition time, source text and character offsets. Reissuing identical content on a later day preserves its timeline position and reuses derived records. [Store](src/nexusgraph/store.py) · [Regression tests](tests/test_engine.py)
- **Auditable identity.** Typed aliases connect source mentions to canonical entities. Reviewed corrections retain prior decisions and can be reversed. [Resolver](src/nexusgraph/extraction.py) · [Alias catalog](data/meridian/manifest.json)
- **Grounded local answers.** The dependency-to-region query checks both directed links and the final region. The regression trace records a wrong answer, an abstention and a corrected result. [Live traces](evidence/live-dependency-query.json)
- **Reproducible evaluation.** Frozen IDs, label hashes, paired outcomes and a separate model follow-up preserve the experimental denominators. The optional EvalForge gate detected a ranking regression. [Cohort](evidence/hotpot-cohort.json) · [Gate decision](evidence/evalforge-ranking-gate.json)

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

### Retrieval by question type

The graph contribution differs by question type. Graph plus text increased complete-chain coverage on bridge questions and reduced it on comparison questions relative to lexical plus dense. The title graph helps when a passage names a second article. Comparison questions can involve two entities that never mention each other. This is a plausible explanation for the pattern. [Per-type results and case counts](evidence/hotpot-retrieval.json)

| Method | Bridge, 316 cases | Comparison, 68 cases |
| --- | ---: | ---: |
| BM25 | 53.2% | 77.9% |
| Dense Nomic | 59.5% | 98.5% |
| Lexical + dense | 63.9% | 97.1% |
| Iterative text | 61.4% | 76.5% |
| Graph traversal | 57.9% | 66.2% |
| Graph + text | 65.5% | 92.6% |
| Graph without path ranking | 30.4% | 77.9% |

Removing path ranking reduced complete support from **228 to 149 cases**, a loss of **20.57 points**. The pinned EvalForge SDK blocked the candidate under the configured quality floor and loss margin. The latency rule remained in review because equivalent per-arm timings were unavailable. [Ranking ablation and gate](evidence/evalforge-ranking-gate.json)

### Local answer generation

The exploratory Qwen3 4B comparison used the same 48 questions for both arms, with 40 bridge and 8 comparison cases. The table includes failed and abstained attempts. [Frozen answer subset](evidence/hotpot-answer-cohort.json) · [Per-case answer and citation scores](evidence/hotpot-answers.json)

| Retrieval | Answer EM | Token F1 | Citation F1 | Joint EM | Joint F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Lexical + dense | 27.1% | 38.8% | 40.3% | 6.3% | 26.0% |
| Graph + text | 35.4% | 44.1% | 39.3% | 2.1% | 27.0% |

![Answer accuracy, citation quality and joint scores for both retrieval arms on the 48-question subset](docs/screenshots/answer-chart.png)

Graph plus text produced more exact answers and fewer exact answer-and-evidence matches. Both methods returned 29 span-valid outputs. Graph plus text had 12 abstentions, 6 invalid outputs and 1 model error. Lexical plus dense had 9 abstentions, 9 invalid outputs and 1 model error. The extractive contract can reject yes/no answers when the source lacks the literal token. The small subset supports exploratory comparisons only. [Generation evidence](evidence/hotpot-answers.json) · [Earlier stopped run](evidence/answer-preflight-unconstrained.json)

### Fictional extraction and resolution

The original Meridian Systems fixture matched all **6 temporal reference cases**, including the transfer boundary, late record, unresolved conflict and retroactive correction. Every exported assertion resolved to its original span. [Fictional verification](evidence/meridian.json)

Both the deterministic and Qwen-assisted pipelines recovered all 51 labeled entity surfaces and 34 labeled relationships under the typed source grammar. The model proposed 52 lines and the validator rejected 18 of them. Typed aliases recovered all six positive pairs with zero false merges among the six negative pairs. Normalized exact matching alone recovered none of the positive alias pairs. These fixtures target specific correctness behaviors, with more diverse extraction and resolution needed before generalizing their scores. [Extraction and resolution measurements](evidence/extraction-and-resolution.json) · [Local model traces](evidence/local-model.json)

The structured preflight exposed a grounding limitation. Qwen3 returned the correct answer in one fictional multi-hop case but cited only one of the two reference assertions. Qwen2.5-Coder cited both assertions for the answerable cases and also gave an unsupported answer on the unanswerable case. The earlier unconstrained run and its failures are preserved. [Schema-constrained trace](evidence/local-model.json) · [Unconstrained trace](evidence/local-model-unconstrained.json)

The final local CLI run answered **West Basin** and cited both directed links for the typed dependency-to-region question. The same question exposed an incorrect but exact-span answer during development. The production graph check now requires both source IDs and verifies the answer against the path endpoint. [Live regression evidence](evidence/live-dependency-query.json)

## Workspaces and screenshots

The captures show the local workbench in saved-evidence mode. Its **Use local runtime** control appears when the loopback API is available. Pages serves the same saved investigation with that control hidden. [Public workbench](https://saipraneeth9955.github.io/nexusgraph-temporal-knowledge-engine/)

### Knowledge Explorer

Select Beacon Gateway, filter for ownership and inspect the source passage. Expand the neighborhood or switch to **List** for keyboard selection. Focus the graph and use the arrow keys to pan. The zoom controls and reset keep the camera independent of the selected entity.

![Knowledge Explorer with Beacon Gateway selected and a retraction displayed in the evidence inspector](docs/screenshots/explorer.png)

### Reasoning Desk

Trace Signal Relay to Harbor Store and then West Basin. In saved mode, the answer comes from the fictional reference. **View path on graph** isolates the supporting links. In local mode, enter a question and optionally request generation. [Highlighted path](docs/screenshots/path.png)

![Reasoning Desk showing West Basin, the two source statements and retrieved passages](docs/screenshots/reasoning.png)

### Temporal Atlas

Set **Valid on** to July 19, 2025. Advance **Known on** from July 19 to August 20 to see the competing ownership claim become retracted. Open a source to inspect the exact revision. [Before the correction](docs/screenshots/conflict.png) · [After the correction](docs/screenshots/correction.png)

![Temporal Atlas displaying ownership history, validity intervals and recorded dates](docs/screenshots/temporal.png)

### Extraction Studio

Compare surface forms with canonical identities. The routing specification names BGW, which the typed alias catalog resolves to Beacon Gateway. Each assertion has a source link and a half-open character interval.

![Extraction Studio with source mentions, canonical relationships, resolution decisions and offsets](docs/screenshots/extraction.png)

### Corpus Registry

Inspect a version's title, source, recorded date and hash. Opening a relationship from the inspector highlights its original text inside the source record.

![Corpus Registry displaying the version list and original Markdown source](docs/screenshots/corpus.png)

### Retrieval Lab

Switch among saved BM25, iterative text and graph traces. Compare ranked passages and path counts for the same fictional question. Local mode also offers dense retrieval and both fusion methods.

![Retrieval Lab with the graph retrieval method selected and ranked evidence passages](docs/screenshots/retrieval.png)

### Evaluation Bench

Review the public retrieval table and open a fictional case to see the corresponding temporal state. The public table reports evidence retrieval. The fictional checks exercise the time model.

![Evaluation Bench showing the HotpotQA methods and separate fictional temporal cases](docs/screenshots/evaluation.png)

[Desktop capture](docs/screenshots/explorer-1920.png) · [Compact desktop](docs/screenshots/explorer-1024.png) · [Mobile capture](docs/screenshots/explorer-390.png) · [Browser measurements](evidence/chrome-capture.json)

## System architecture

The local runtime owns the database and model connection. The static deployment serves the checked-in workbench and a JSON snapshot. The benchmark runner reads its own candidate articles and writes per-case measurements. [Architecture notes](docs/architecture.md) · [Pages workflow](.github/workflows/pages.yml)

```mermaid
flowchart TB
  CLI["Python SDK and CLI"] --> Engine["Knowledge engine"]
  API["FastAPI on loopback"] --> Engine
  Engine --> DB[("SQLite")]
  Engine --> Model["Optional local Ollama"]
  Browser["Browser in local mode"] --> API
  Engine --> Export["Fictional snapshot export"]
  Run["HotpotQA runner"] --> Results["Saved measurements"]
  Results --> Export
  Export --> Pages["Static GitHub Pages"]
  Pages --> Replay["Browser in saved mode"]
```

### Data flow

The ingestion transaction stores the original document, line chunks, mentions and assertions together. A query selects the visible versions, ranks original passages and returns paths whose supporting spans fit the evidence budget. [Ingestion and storage](src/nexusgraph/store.py) · [Query implementation](src/nexusgraph/retrieval.py)

```mermaid
flowchart TD
  Text["UTF-8 text or Markdown"] --> Validate["Validate and fingerprint"]
  Validate --> Version["Store version and line chunks"]
  Validate --> Parse["Parse typed assertions"]
  Parse --> Resolve["Resolve source mentions"]
  Resolve --> Claims["Store assertions with offsets"]
  Version --> View["Select recorded and valid dates"]
  Claims --> View
  View --> Rank["Rank text and graph evidence"]
  Rank --> Passages["Return source passages and paths"]
  Passages --> Answer["Optional structured answer"]
  Answer --> Check["Validate citations or abstain"]
```

### Graph schema

A relationship is an assertion with two source mentions. Each mention points to a typed canonical entity. Multiple versions can support the same relationship independently. A chunk and an assertion share a source version and character offsets. The retrieval join uses those offsets. [SQLite definitions and indexes](src/nexusgraph/store.py)

```mermaid
erDiagram
  DOCUMENT ||--o{ VERSION : records
  VERSION ||--o{ CHUNK : contains
  VERSION ||--o{ MENTION : anchors
  VERSION ||--o{ ASSERTION : supports
  ENTITY ||--o{ MENTION : resolves
  MENTION ||--o{ ASSERTION : subject
  MENTION ||--o{ ASSERTION : object
  MENTION ||--o{ RESOLUTION_EVENT : reviewed
  ENTITY ||--o{ RESOLUTION_EVENT : previous
  ENTITY ||--o{ RESOLUTION_EVENT : replacement
```

| Record | Identity and evidence |
| --- | --- |
| `document` | Stable source slug, title and source label. |
| `version` | Document ID, recorded day, UTC acquisition timestamp, SHA-256, original body, parse status and version metadata. The document and recorded day are unique together. |
| `chunk` | Version, start and exclusive end offsets, original line text. |
| `entity` | Canonical name, type and normalized key. Uniqueness is scoped to type. |
| `mention` | Version, surface text, offsets, resolved entity and decision. |
| `assertion` | Version, subject and object mention IDs, predicate, exact span and validity bounds. |
| `resolution_event` | Mention, prior and replacement entity IDs, previous decision and review timestamp. |
| `configuration` | The persisted typed alias catalog for this database. |

Version IDs derive from the source slug, recorded day and content hash. Chunk and assertion IDs derive from the version and start offset. A mention also includes its end offset. All spans use zero-based Unicode code points with exclusive ends. [ID construction](src/nexusgraph/store.py)

### Temporal semantics

**Valid on** asks when the relationship applies. **Known on** selects the latest revision of each document recorded on or before that day. UTC acquisition time records physical ingestion separately. The query can replay a late-arriving revision using its declared recorded day. [Time model](docs/architecture.md)

- Validity uses `[valid_from, valid_to)`. A missing end is open. A missing start yields an undated assertion, visible in history only.
- A new source revision supersedes prior assertions from that source. A tombstone removes its active claims while preserving earlier evidence.
- An applicable retraction withdraws the named owner-service pair. Competing active owners produce a conflict. The local engine also checks for competing `LEADS` targets for one subject.
- Reviewed mention corrections apply to the current identity map even when querying earlier dates. The review log retains the changes.

All six fictional ownership checks below passed. Compare the two July rows to isolate the effect of the later correction. [Reference cases](data/meridian/reference.json) · [Observed results](evidence/meridian.json)

| Valid on | Known on | Beacon Gateway outcome |
| --- | --- | --- |
| 2025-03-31 | 2025-08-20 | Atlas Platform |
| 2025-04-01 | 2025-08-20 | Edge Reliability |
| 2025-05-03 | 2025-05-03 | Atlas Platform, before the revised ledger arrived |
| 2025-07-19 | 2025-07-19 | Conflict between Edge Reliability and Risk Engineering |
| 2025-07-19 | 2025-08-20 | Edge Reliability, after the retroactive withdrawal |
| 2022-04-01 | 2025-08-20 | Missing evidence |

### Execution sequence

The client sends a question and both dates. The engine reads visible evidence, ranks it and checks the result. A model call is optional. The response always includes the retrieved evidence and any fully supported paths.

```mermaid
sequenceDiagram
  participant U as Client
  participant E as Engine
  participant D as SQLite
  participant M as Ollama
  U->>E: Query and dates
  E->>D: Read snapshot
  D-->>E: Spans and IDs
  E->>E: Rank evidence
  opt Generate
    E->>M: Query and evidence
    M-->>E: Answer and IDs
    E->>E: Verify citations
  end
  E-->>U: Evidence and status
```

## Engineering decisions

| Layer | Choice and trade-off |
| --- | --- |
| Python 3.12 and uv | One installable package serves the SDK, CLI, API and experiment runner. The lockfile pins dependencies. [Package](pyproject.toml) · [Lock](uv.lock) |
| SQLite | Transactions and indexed joins fit a local, bounded graph. Neo4j would add a separate JVM and operational memory budget. A larger graph would justify measuring a dedicated graph service. [Research register](docs/research.md) |
| FastAPI and Pydantic | Request validation and OpenAPI expose the local engine. The single-process query lock rejects concurrent requests while one is running. [API](src/nexusgraph/api.py) |
| DuckDB | The benchmark extra reads the pinned Parquet split locally. The operational store remains SQLite. [Runner](src/nexusgraph/benchmark.py) |
| Ollama | Local embeddings and generation keep document text on the workstation. Model load, quantization and available device memory affect latency. [Model cards](docs/model-and-data.md) |
| Static hosting | Pages ships a portable evidence bundle. Interactive ingestion and inference require a local checkout. [Deployment](.github/workflows/pages.yml) |

### Native JavaScript and Canvas

The workbench has one navigation shell, a shared selection and a bounded graph. Native ES modules keep the deployed files directly inspectable. Hash navigation works under the GitHub Pages repository path. The build checks JavaScript syntax and snapshot integrity. The browser loads HTML, CSS, JavaScript and JSON directly. [Workbench entry point](web/index.html) · [Build scripts](package.json)

Canvas draws the edges, arrowheads and relationship labels. Native buttons represent entities and support keyboard focus. A table exposes the selected neighborhood through a second interaction route. Pan and zoom update the camera through animation frames, with a resize observer maintaining the drawing surface. The display caps the visible graph at 36 entities. [Graph and list implementation](web/app.js) · [Browser journeys](tests/browser/workbench.spec.mjs)

React would help coordinate a larger component tree and more independent views. TypeScript would catch mismatches between live API responses and saved JSON at build time. Both would add a frontend build step. The current implementation relies on backend contracts, snapshot checks and browser tests for those boundaries. React is a development dependency for the Remotion video. [Video composition](scripts/remotion-entry.jsx) · [Snapshot checks](scripts/check-snapshot.mjs)

### Repository map

| Path | Responsibility |
| --- | --- |
| [src/nexusgraph](src/nexusgraph/) | Engine, extraction, resolution, models, retrieval, CLI, API and evaluation |
| [data/meridian](data/meridian/) | Original fictional records, alias catalog and reference annotations |
| [web](web/) | Static workbench and exported snapshot |
| [evidence](evidence/) | Cohort manifests, per-case outcomes, model traces and resource measurements |
| [tests](tests/) | Python, Node and browser verification |
| [scripts](scripts/) | Reproduction, model preflight, EvalForge adapter and media capture |
| [docs](docs/) | Design, research, methodology, verification and presentation assets |

## Install and run

### Fresh workstation

Start with Git, uv and Node.js 24 with npm. For browser checks, use Chrome or Playwright Chromium. The reference workstation used Windows 11, a Ryzen 7 6800H, 16 GB RAM and an RTX 3050 Laptop GPU with 4 GB VRAM. Static playback and deterministic checks run on CPU. Local inference requires Ollama and enough memory for the selected model. [Resource samples](evidence/resources.json) · [Model measurements](evidence/local-model.json) · [GPU-free CI](.github/workflows/verify.yml)

```powershell
git clone https://github.com/SaiPraneeth9955/nexusgraph-temporal-knowledge-engine.git
cd nexusgraph-temporal-knowledge-engine
uv python install 3.12
uv sync --locked --extra benchmark
npm ci
```

Run from the repository root so the demo loader can locate the corpus and the local server can serve the workbench. The optional benchmark extra installs DuckDB. [Python lock](uv.lock) · [Node lock](package-lock.json)

### Quick start

```powershell
uv run nexusgraph seed
uv run nexusgraph graph --valid 2025-07-19 --recorded 2025-07-19 --history
uv run nexusgraph serve
```

Open [the local workbench](http://127.0.0.1:8000/) and select **Use local runtime**. The initial saved view is dated August 20, 2025. In **Temporal Atlas**, choose Beacon Gateway and set both dates to July 19, 2025 to inspect the dispute. [Reference dates](data/meridian/reference.json)

For local inference, start Ollama and install the weights in another terminal. The graph-only retrieval command works without inference. [Runtime configuration](src/nexusgraph/models.py)

```powershell
ollama pull nomic-embed-text
ollama pull qwen3:4b
ollama list
uv run nexusgraph query "Where does the storage service that Signal Relay depends on run?" --method graph --valid 2025-08-20 --recorded 2025-08-20 --generate
```

### Configuration reference

| Setting | Default or bound |
| --- | --- |
| `--db` | `.local/nexusgraph.sqlite`. Place before the subcommand. |
| `serve --port` | `8000`, bound to `127.0.0.1`. |
| `--recorded`, `--valid` | ISO calendar dates. The engine defaults to the current UTC day. |
| `--method` | `graph`, `bm25`, `dense`, `hybrid`, `iterative` or `graph-hybrid`. |
| `--generate` | Opt-in local generation. API equivalent is `generate: true`. |
| Document input | UTF-8 Markdown or text, up to 256,000 bytes. IDs are safe slugs up to 96 characters. |
| Question and passages | Up to 500 question characters. SDK `k` defaults to 8, range 1–20, with a 4,000-character evidence budget. |
| Traversal | Up to 8 seeds and 16 neighbors per expansion. Defaults are 2 hops and 40 paths. The traversal helper allows up to 4 hops and 100 paths. |
| Store reads | Up to 2,000 assertion rows, chunks or document versions per respective read. A truncated graph blocks generation. |
| `NEXUSGRAPH_MODEL` | `qwen3:4b` on `http://127.0.0.1:11434`. The embedding tag is `nomic-embed-text:latest`. |
| Generation | Temperature 0, seed 6419, 3,072 context tokens, up to 256 generated tokens and 90-second model HTTP timeout. |
| `NEXUSGRAPH_WEB_URL` | Optional browser test or capture origin. Use a root origin for the unmodified test suite. |
| `NEXUSGRAPH_BROWSER` | `chrome` by default. CI uses `chromium`. |

[CLI defaults](src/nexusgraph/cli.py) · [Store limits](src/nexusgraph/store.py) · [Retrieval bounds](src/nexusgraph/retrieval.py) · [Model options](src/nexusgraph/models.py) · [Browser configuration](playwright.config.mjs)

## SDK, CLI and API

### Python SDK

Run this example from the checkout with `uv run python example.py`. It creates a temporary database, loads Meridian Systems, retrieves evidence without a model and checks a cited span against the stored document.

```python
from pathlib import Path
from tempfile import TemporaryDirectory

from nexusgraph.demo import seed
from nexusgraph.retrieval import investigate

with TemporaryDirectory() as folder:
    store = seed(Path(folder) / "investigation.sqlite")
    result = investigate(
        store,
        "Where does the storage service that Signal Relay depends on run?",
        valid="2025-08-20",
        recorded="2025-08-20",
    )
    for passage in result["evidence"]:
        body = store.passage(passage["version_id"])["body"]
        assert body[passage["start"]:passage["end"]] == passage["text"]
        print(passage["title"], passage["text"])
    print("Evidence paths", result["paths"])
```

For a custom corpus, instantiate `Store(Path("custom.sqlite"))` and call `store.ingest(key, title, text, recorded, source)`. The `Store` constructor accepts a `Resolver` with a type-scoped alias catalog. [Store and SDK](src/nexusgraph/store.py) · [Retrieval contract](src/nexusgraph/retrieval.py)

### CLI reference

Use `uv run nexusgraph --help` for global options and `uv run nexusgraph query --help` for a subcommand. JSON results go to standard output. Handled input, file and model errors return a structured message and exit code 2. [CLI source](src/nexusgraph/cli.py)

| Subcommand | Operation |
| --- | --- |
| `seed` | Load the fictional corpus and its alias catalog into the selected database. |
| `ingest FILE --id SLUG` | Add a text or Markdown version. Optionally set `--title`, `--source` and `--recorded`. |
| `graph [--history]` | Print the dated graph. Include historical, superseded and undated claims with `--history`. |
| `query QUESTION` | Return ranked evidence, paths and conflict status. Set dates, method and optional generation. |
| `resolve MENTION [CANONICAL]` | Review a mention's identity. Omitting the canonical name reverses the latest move. |
| `remove ID --recorded DAY` | Record a tombstone for a source. Older versions remain available. |
| `export [--output PATH] [--results PATH]` | Rebuild the fictional snapshot and fixture checks in a temporary store. The default paths are `web/snapshot.json` and `evidence/meridian.json`. |
| `serve [--port PORT]` | Serve the local API and workbench. |

Use a separate database for this ingestion example. It demonstrates versioning and removal without changing the seeded investigation. [Routing source](data/meridian/routing-2025-02-20.md)

```powershell
uv run nexusgraph --db .local/example.sqlite ingest ./data/meridian/routing-2025-02-20.md --id routing --recorded 2025-02-20
uv run nexusgraph --db .local/example.sqlite query "What does Signal Relay depend on?" --method bm25 --valid 2025-08-20 --recorded 2025-08-20
uv run nexusgraph --db .local/example.sqlite remove routing --recorded 2025-09-01
uv run nexusgraph --db .local/example.sqlite graph --valid 2025-08-20 --recorded 2025-09-01 --history
```

For a portable JSON result from a custom store, redirect a `graph` or `query` response. The `export` command specifically rebuilds Meridian Systems. [Snapshot generator](src/nexusgraph/demo.py)

### API examples

With the server running, open [interactive API documentation](http://127.0.0.1:8000/docs) or [OpenAPI JSON](http://127.0.0.1:8000/openapi.json). The API expects JSON for POST requests. [Request models and error handling](src/nexusgraph/api.py)

| Request | Response |
| --- | --- |
| `GET /api/health` | Readiness and local mode. |
| `GET /api/graph?valid=2025-07-19&recorded=2025-07-19&history=true` | Entities, assertions, dates and truncation flag. |
| `GET /api/documents` | Version metadata, excluding document bodies. |
| `GET /api/documents/{version}` | One source version with its original body. |
| `POST /api/documents` | Version ID, status and assertion count for a fresh ingestion. |
| `POST /api/query` | Ranked evidence, selected paths, conflict and truncation flags, timing and optional generation. |

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
$document = @{
  id = "catalog-note"
  title = "Catalog note"
  format = "txt"
  recorded = "2025-08-20"
  text = "Catalog [Service] runs in West Basin [Region] from 2025-01-01."
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/documents -ContentType application/json -Body $document
```

The seeded ownership dispute can be queried without starting a model. The conflict check runs before generation. [API tests](tests/test_engine.py) · [Dispute fixture](evidence/meridian.json)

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

Unknown versions return HTTP 404. Invalid inputs return 422. A concurrent query can return 429 and an unavailable model can return 503. Cross-origin writes, incorrect content types and oversized requests are rejected before ingestion. [Local API](src/nexusgraph/api.py)

## Data and model provenance

| Source | Scope and license |
| --- | --- |
| HotpotQA distractor validation | The pinned mirror holds 7,405 questions in a 27,452,575-byte Parquet file. Data uses CC BY-SA 4.0 and upstream code uses Apache-2.0. The downloader checks SHA-256. Published results contain case IDs and measurements. [Data card](docs/model-and-data.md) · [Acquisition and validation](src/nexusgraph/benchmark.py) · [Frozen manifest](evidence/hotpot-cohort.json) |
| Meridian Systems | Original fictional Markdown sources under the repository's MIT license. The manifest lists revisions, source labels and aliases. [Corpus](data/meridian/manifest.json) · [Claim references](data/meridian/claim-reference.json) · [Temporal and resolution references](data/meridian/reference.json) |
| Nomic Embed Text | The Ollama F16 build supplies 768-dimensional query and document embeddings. The upstream model uses Apache-2.0. [Model card and digest](docs/model-and-data.md) |
| Qwen3 4B | The Q4_K_M local build supports structured extraction and generation. Apache-2.0. [Model card and digest](docs/model-and-data.md) |
| Qwen2.5-Coder 3B | The Q4_K_M development comparator uses the Qwen Research License. [Model card and digest](docs/model-and-data.md) |

The public evaluation ranks the supplied candidate articles for each question. Exposure to Wikipedia and benchmark material during pretraining is unknown. [Dataset and model cards](docs/model-and-data.md) · [Source register](docs/research.md)

## Extraction and entity resolution

The parser reads typed statements embedded in Markdown or text. A line ends with a period. Dates are optional, and an end date requires a start date. Ordinary prose remains searchable as source text. [Grammar](src/nexusgraph/extraction.py)

```text
Atlas Platform [Team] owns Beacon Gateway [Service] from 2023-03-01 until 2025-04-01.
Edge Reliability [Team] owns Beacon Gateway [Service] from 2025-04-01.
BGW [Service] depends on Signal Relay [Service] from 2024-05-01.
```

The supported types are Service, Team, Person, Document and Region. Predicates cover dependency, ownership, leadership, location, documentation, support and ownership retraction. The assisted extraction experiment asks Qwen to propose line numbers and accepts only lines that pass the same grammar. The standard ingestion path uses the deterministic parser. [Model-assisted selector](src/nexusgraph/model_extraction.py) · [Scoring](scripts/extraction_scores.py)

Normalization uses Unicode NFKC, case folding and token boundaries. A unique typed alias can link BGW to Beacon Gateway. The ambiguous alias Relay stays unresolved between Signal Relay and Shadow Relay. Fuzzy scores provide review suggestions only. A correction changes a mention's canonical identity while preserving the original surface. [Alias catalog](data/meridian/manifest.json) · [Auditable correction](src/nexusgraph/store.py)

## Retrieval algorithms

The local engine ranks line chunks and typed assertions. The benchmark uses title-prefixed candidate sentences. Its graph connects article titles through literal mentions in the supplied text. Both use bounded ranking and original source evidence. [Local retrieval](src/nexusgraph/retrieval.py) · [HotpotQA adapter](src/nexusgraph/benchmark.py)

| Method | Mechanism |
| --- | --- |
| BM25 | Token matching with inverse document frequency, term saturation and length normalization. Parameters are `k1=1.2` and `b=0.75`. |
| Dense | Cosine similarity over Nomic embeddings with distinct query and document prefixes. |
| Lexical + dense | Reciprocal rank fusion sums `1 / (30 + rank)` across the two rankings. |
| Iterative text | A second lexical pass expands the question with a bridge title or new terms from leading passages. The local engine uses frequent terms. |
| Graph traversal | The local engine expands active, cycle-free neighborhoods from matched entity names and aliases. The benchmark starts from up to three relevant titles and traverses up to two hops. |
| Graph + text | Fuse lexical, dense and graph ranks over the same candidate pool. |
| Graph without path ranking | Benchmark ablation using graph distance alone. The ranked variant adds BM25, a distance bonus and a bonus for bridge sentences. |

For the typed dependency-to-region query, the local graph requires a directed dependency followed by a location assertion. The model must return both source IDs. The engine then recovers exact quotes and checks the answer against the region endpoint. It abstains on an incomplete or ambiguous chain. General extractive answers have weaker validation. [Grounding implementation](src/nexusgraph/models.py) · [Regression evidence](evidence/live-dependency-query.json)

## Evaluation and statistics

- **Cohort.** Seed 6419 orders questions by a SHA-256 key. The manifest reserves 48 development questions and 384 held-out questions. Filtering excludes duplicate normalized question sets, identical candidate-title sets, shared development titles and cross-split token Jaccard similarity of at least 0.8. The answer study selects a separate 48-case subset of the held-out IDs. [Selection code](src/nexusgraph/benchmark.py) · [Answer protocol](docs/answer-protocol.md)
- **Evidence budget.** All retrieval arms receive up to eight sentences and 4,000 characters. Gold supporting facts enter scoring after ranking. Support precision, recall and F1 use sentence IDs. MRR reflects the first relevant sentence. Complete-chain coverage requires every labeled supporting sentence. [Evaluation protocol](docs/protocol.md)
- **Paired analysis.** The primary comparison is graph plus text minus iterative text. The bootstrap uses 2,000 draws and groups by the alphabetically first gold support title. This yielded 384 groups. Other shared titles can introduce residual dependence. The prespecified criterion required a gain of at least five points and a positive lower interval endpoint. The primary comparison met it. The lexical-dense comparison is exploratory. [Results](evidence/hotpot-retrieval.json) · [Diagnostics](evidence/hotpot-diagnostics.json)
- **Answers.** Exact match and token F1 use normalized text. Joint exact match requires the answer and full supporting set to match. Joint F1 combines answer and evidence precision and recall. Failed outputs stay in the denominator. The benchmark used general extractive validation. The later typed chain check applies to the local fixture regression. [Answer scorer](scripts/evaluate_answers.py) · [Answer outcomes](evidence/hotpot-answers.json)
- **Fictional checks.** Entity scores use distinct source, surface and type tuples. Relationship scores use source and subject-predicate-object tuples. Resolution compares annotated pairs. Temporal checks compare observed owners and states with independently authored expectations. [Scoring script](scripts/extraction_scores.py) · [Fictional results](evidence/meridian.json)

## Performance and resources

These measurements cover the reference workstation and the small fictional corpus. The resource script creates fresh database files while the filesystem cache can remain warm. The warm graph and query measurements reuse an existing store. [Raw samples and environment](evidence/resources.json)

| Local fixture stage | Median over 30 repetitions |
| --- | ---: |
| Read Markdown inputs | 4.01 ms |
| Extract typed statements in memory | 0.55 ms |
| Build and ingest a fresh SQLite database | 380.90 ms |
| Recheck unchanged ingestion | 35.74 ms |
| Insert one new source | 17.10 ms |
| Query a warm graph | 4.30 ms |
| Retrieve evidence from a warm graph | 13.96 ms |

The measured database occupied 126,976 bytes. Peak Python working set was about 30.5 MiB. The Qwen preflight sampled a device-wide GPU peak of 2,640 MiB, including other workstation activity. [Process measurements](evidence/resources.json) · [GPU samples](evidence/local-model.json)

On HotpotQA, median BM25 ranking took 1.21 ms, the second iterative pass took 0.61 ms, and graph construction and ranking took 1.90 ms. Dense ranking took 6.34 ms after embedding. Cache misses added a median 531.92 ms per case. Measured throughput was about 75 newly embedded sentences per second. These are stage measurements with overlapping work across arms. [Raw stage timings](evidence/hotpot-retrieval.json) · [Throughput calculation](evidence/hotpot-diagnostics.json)

The answer follow-up recorded median model-call times of 4.39 s for lexical plus dense and 3.99 s for graph plus text. Model residency and question order affect these figures. [Generation timings](evidence/hotpot-answers.json)

## Verification and security

The engine suite exercises transactions, source offsets, interval boundaries, identity corrections, traversal limits, conflict handling, citation checks and API contracts. CI also runs browser tests, dependency audits, evidence checks and a history scan. [Python tests](tests/test_engine.py) · [Browser tests](tests/browser/workbench.spec.mjs) · [Verification workflow](.github/workflows/verify.yml)

Chrome checks covered five viewport sizes from 390 × 844 to 1920 × 1080, including keyboard navigation, pan, zoom, source inspection and reduced motion. Axe reported zero violations for the tested rule sets on all seven desktop views and the mobile entity table. One local Lighthouse run recorded 88 performance and 100 each for accessibility, best practices and SEO. These checks leave screen-reader behavior untested. [Browser evidence](evidence/chrome-capture.json) · [Local verification record](evidence/verification-local.json) · [Verification notes](docs/verification.md)

The backend binds to loopback, checks request sizes and origins, and uses parameterized SQL. The UI escapes source text. Model prompts treat the document as untrusted data and expose no external tools. A malicious or misleading passage can still influence the model. Use the service in a trusted single-user environment. [Threat model](docs/security.md) · [Security reporting](SECURITY.md)

## Reproduce the evidence

### Verify the published files

Use these checks to inspect the frozen results without running inference. The verifier recomputes the retrieval summary, checks the case IDs and source hashes, and rebuilds the fictional graph in a temporary database. [Evidence verifier](scripts/verify_evidence.py)

```powershell
uv run python scripts/verify_evidence.py
uv run ruff check .
uv run pytest -q
npm run build
npm test
npx playwright install chromium
$env:NEXUSGRAPH_BROWSER = "chromium"
npm run test:browser
```

### Rebuild the experiments

Use a separate checkout for a fresh run. Some scripts write directly to `evidence/`. The acquisition command checks the pinned artifact and stores it under `.local/`. The checked-in manifest is the reference cohort. Verify model tags against the recorded digests before inference. [Model cards](docs/model-and-data.md) · [Frozen cohort](evidence/hotpot-cohort.json)

```powershell
uv run --extra benchmark python -m nexusgraph.benchmark fetch
uv run --extra benchmark python -m nexusgraph.benchmark freeze --manifest .local/check-cohort.json
Get-FileHash .local/check-cohort.json, evidence/hotpot-cohort.json
uv run --extra benchmark python -m nexusgraph.benchmark run --split development --output .local/dev-run.json
uv run --extra benchmark python -m nexusgraph.benchmark run --output evidence/hotpot-retrieval.json
uv run --extra benchmark python scripts/evaluate_answers.py
uv run python scripts/model_preflight.py
uv run python scripts/extraction_scores.py
uv run python scripts/measure_resources.py
uv run nexusgraph export
uv run python scripts/verify_evidence.py
```

The development comparison and held-out run use distinct outputs. The runner writes per-case checkpoints under `.local/`. Model outputs and wall times can vary across installations. The model preflight also requires `qwen2.5-coder:3b`. [Runner](src/nexusgraph/benchmark.py) · [Preflight](scripts/model_preflight.py)

### Optional EvalForge check

Use a clean checkout of the pinned [EvalForge revision](https://github.com/SaiPraneeth9955/evalforge-ai-release-intelligence/tree/bff713646dd090d9eba3d914b76440a7ae125c19) and the saved retrieval results. The adapter verifies the revision and imports its comparison and policy functions. A `BLOCK` decision is the expected outcome for the disabled-ranking candidate. [Adapter](scripts/evalforge_adapter.py) · [Recorded decision](evidence/evalforge-ranking-gate.json)

```powershell
uv run python scripts/evalforge_adapter.py ../evalforge-ai-release-intelligence --output .local/ranking-gate.json
```

### Rebuild the presentation

Start the local server, then capture the workbench and render the captioned walkthrough. Remotion uses React for the video composition. FFmpeg encodes the clip and FFprobe records its duration. [Capture script](scripts/capture.mjs) · [Video renderer](scripts/demo-video.mjs) · [Caption source](docs/demo/captions.json) · [Media report](docs/demo/ffprobe.json)

```powershell
$env:NEXUSGRAPH_WEB_URL = "http://127.0.0.1:8000/"
npm run capture
node scripts/demo-video.mjs
```

The answer chart uses the two arms and five metrics from the saved answer summary. The chart values are also available in the [answer table](#local-answer-generation). [Source measurements](evidence/hotpot-answers.json)

## Troubleshooting

| Symptom | Check |
| --- | --- |
| The workbench shows a loading error | Serve the repository over HTTP. The browser fetches `snapshot.json` relative to the page. |
| The local runtime control is missing | Open the loopback server and check `/api/health`. Pages provides saved evidence. |
| A graph is empty | Check the database path, seed status, valid day and recorded day. Use `graph --history` to inspect old or undated claims. |
| A document has no assertions | Check the exact typed syntax, verb, capitalization and final period. Free prose remains available to text retrieval. |
| A revised document is rejected | Use a new recorded day for a changed version. Each document supports one version per recorded day. |
| A model call fails | Check `ollama list`, the loopback service, model digest, and the execution context's access to port 11434. |
| A query returns a conflict or abstention | Inspect the selected claims. A disputed owner, incomplete path or unsupported answer can prevent generation. |
| Benchmark download fails verification | Check the pinned URL, file size and SHA-256 before reattempting acquisition. |
| Browser tests fail on Pages | The checked-in suite uses root-relative navigation. Use the local server for the stock suite or preserve the repository prefix in a hosted test. |

## Limitations

- The small typed corpus favors exact extraction and curated aliases. Its scores describe the fixture and leave unconstrained documents and harder identity cases open.
- The benchmark measures candidate-restricted retrieval. The title graph misses implicit references, and the iterative baseline uses lexical expansion. Open-corpus transfer remains unmeasured.
- Exact source spans can support a mistaken conclusion. The directed check covers a specific dependency-to-region pattern. The answer study retains the original extractive contract and its failures.
- The store bounds reads and rebuilds local retrieval structures per query. Larger corpora require additional performance and coverage testing.
- The static site replays evidence. Live inference and ingestion depend on a trusted local runtime.

## Prioritized roadmap

1. **Improve answer validation.** Expand directed checks to ownership and responsibility questions. Add independently reviewed citation entailment and explicit support for yes/no questions.
2. **Test retrieval at broader scale.** Evaluate an open corpus, a stronger iterative baseline and shared-title grouping. Measure the marginal cost of graph traversal against lexical plus dense retrieval.
3. **Broaden extraction and resolution.** Add unstructured documents, difficult same-type identity collisions and a larger temporal holdout before interpreting the fixture scores as evidence of general performance.
4. **Extend operational verification.** Profile larger graph views, evaluate persistent indexes and run screen-reader journeys alongside keyboard and axe testing.

## Documentation and contribution

| Topic | References |
| --- | --- |
| Architecture and design | [Architecture and schema](docs/architecture.md) · [Research and product references](docs/research.md) |
| Evaluation | [Retrieval protocol](docs/protocol.md) · [Answer protocol](docs/answer-protocol.md) · [Model and dataset cards](docs/model-and-data.md) |
| Measurements | [Retrieval](evidence/hotpot-retrieval.json) · [Generation](evidence/hotpot-answers.json) · [Extraction and resolution](evidence/extraction-and-resolution.json) · [Temporal checks](evidence/meridian.json) |
| Verification | [Evidence checks](scripts/verify_evidence.py) · [Browser and resource notes](docs/verification.md) · [README coverage audit](docs/readme-audit.md) |
| Security | [Threat boundary](docs/security.md) · [Reporting](SECURITY.md) |
| Portfolio | [Interview guide and résumé bullets](docs/interview.md) · [Briefing](docs/demo/briefing.pdf) · [Captioned demonstration](docs/demo/nexusgraph.mp4) |
| Contribution | [Contributing guide](CONTRIBUTING.md) · [MIT license](LICENSE) |

Keep input data and model weights local. When updating an experiment, preserve prior evidence, record the new protocol and link quantitative claims to the resulting measurements.
