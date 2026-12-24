# Architecture and semantics

## Components

```mermaid
flowchart LR
  A[UTF-8 Markdown or text] --> B[Validate and fingerprint]
  B --> C[Typed assertion extractor]
  C --> D[Typed resolver]
  B --> E[(SQLite version and evidence store)]
  D --> E
  E --> F[As-of snapshot]
  F --> G[BM25 / dense / iterative / graph ranking]
  G --> H[Bounded source passages]
  H --> I[Ollama structured generator]
  I --> J[Exact citation and answer-span validation]
  H --> K[FastAPI and saved snapshot export]
  J --> K
  K --> L[Investigation workbench]
```

The graph is an indexed SQLite representation. Python applies date and contradiction semantics before bounded, deterministically ordered traversal. The live workbench reads the loopback API. Pages serves checked-in synthetic graph and experiment summaries.

## Schema

```mermaid
erDiagram
  DOCUMENT ||--o{ VERSION : records
  VERSION ||--o{ CHUNK : divides
  VERSION ||--o{ MENTION : anchors
  VERSION ||--o{ ASSERTION : supports
  ENTITY ||--o{ MENTION : resolves
  MENTION ||--o{ ASSERTION : subject
  MENTION ||--o{ ASSERTION : object
  MENTION ||--o{ RESOLUTION_EVENT : documents
```

Document slugs identify logical sources. Version IDs include the document ID, recorded day and SHA-256 of UTF-8 text. Chunk and assertion IDs derive from version and character offset. End offsets are exclusive and count Python Unicode code points. SQLite persists both source-facing mention text and canonical entity identity. Multiple documents can support the same asserted relationship while retaining distinct provenance.

## Time model

- **Valid time** answers when the asserted relation applies. The lower endpoint is inclusive and the upper endpoint is exclusive. A missing upper endpoint is open-ended. Absent lower dates mark assertions as undated and exclude them from active dated retrieval.
- **Recorded time** chooses the latest version of each source whose recorded day does not exceed the requested date. Physical UTC acquisition time is also stored for provenance. Recorded days use day resolution and may arrive out of order.
- **Supersession and removal** are new source versions. Earlier versions and their spans remain queryable. A removal is an empty tombstone revision.
- **Conflict** arises from competing active canonical owners of one service. The in-scope retraction predicate withdraws only the named owner-service pair for its applicable dates. Competing source records stay inspectable.
- **Correction review** updates a mention's canonical identity and records the prior state. Temporal queries use the current reviewed identity map even for older factual snapshots. Review events are auditable separately.

## Execution sequence

```mermaid
sequenceDiagram
  participant U as Workbench or CLI
  participant S as SQLite store
  participant R as Retrieval
  participant O as Ollama
  U->>S: Ingest document revision
  S-->>U: Persisted version and claim count
  U->>R: Question, valid day, recorded day
  R->>S: Visible source versions and assertions
  S-->>R: Tagged claims and original passages
  R-->>U: Ranked evidence and selected paths
  opt Local generation requested
    R->>O: Question and bounded untrusted evidence
    O-->>R: Structured answer and claimed quotes
    R-->>U: Span validation, uncertainty or abstention
  end
```

Ingestion uses an immediate transaction. Same-day identical submissions are idempotent. A later revision with identical bytes reuses derived evidence rather than invoking extraction. Invalid dates or unsupported encodings abort ingestion atomically. SQLite source and destination lookup indexes and traversal limits keep operation predictable in the intended corpus.

## Retrieval designs

The local application ranks text lines and typed edges. Its bounded traversal uses explicit canonical names or aliases as seeds. Predicate cues from the question influence path ranking, with traversal budgets for hops, neighbors and total paths. Graph-plus-text uses reciprocal rank fusion.

The HotpotQA adapter uses source-derived title mentions as graph edges and sentence spans as passages. Its iterative baseline expands a second lexical query from initial evidence. Embedding retrieval uses Nomic vectors and cosine. The experimental adapter operates on each question's candidate articles, so its graph addresses the benchmark's candidate-restricted task.

For a typed dependency-to-region question, graph generation scopes input to the directed dependency and location assertions and requires both stable source IDs. The engine recovers the exact quotes from those stored spans and checks the generated region against the path endpoint. Missing, disputed, ambiguous or unsupported chains produce abstentions. General benchmark questions use the experimental extractive validator described in the answer protocol.
