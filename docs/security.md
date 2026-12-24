# Threat boundary

NexusGraph is a single-user workstation tool. The backend binds to loopback and accepts local trusted-host names. A same-origin check protects browser writes. POST bodies require JSON and an explicit bounded Content-Length. The project expects the operator to control the database directory and the local model process.

- Input filenames are handled by the CLI and limited to Markdown or UTF-8 plain text. API document identifiers are safe slugs. Neither ingestion path evaluates HTML, macros or code.
- Document claims resolve against their original character spans. Browser strings are HTML-escaped. SQLite statements bind user values as parameters. The interpolated SQL fragments are internal literals.
- Documents are untrusted evidence in model prompts. Prompts give the model no external tools. The local endpoint is fixed to loopback and the HTTP client disables proxies. A bounded context, fixed JSON schema, exact quote matching and conflict-aware abstention limit data exposure and unsupported outputs.
- An exact quote can still support an incorrect inference. The system preserves sources for review. It does not provide a semantic security boundary against all prompt injection or guarantee cited entailment.
- The public Pages bundle serves the original fictional documents and aggregate metrics plus per-workspace saved traces. Restricted benchmark passages and workstation database files are excluded from publication.
- Reproducible CI checks locked dependencies, history for accidentally committed secrets, static evidence integrity, backend behavior and browser journeys.

Authorization, multi-tenant isolation, authentication, high-throughput serving, hostile local processes and deletion from backups are outside the current threat model.
