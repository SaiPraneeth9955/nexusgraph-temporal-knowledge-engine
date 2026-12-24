# README coverage audit

The audit compares the [checkpoint README](https://github.com/SaiPraneeth9955/nexusgraph-temporal-knowledge-engine/blob/4b8e107d9293ed14870754342bb9da815259014a/README.md) with the 40 requirements in Section 30. The [pinned EvalForge README](https://github.com/SaiPraneeth9955/evalforge-ai-release-intelligence/blob/bff713646dd090d9eba3d914b76440a7ae125c19/README.md) sets the reference for direct evidence links, inline walkthroughs, runnable examples and clear limits.

**Present** means the checkpoint covered the requirement directly. **Linked** means a supporting document held the detail. **Partial** means the checkpoint omitted a requested element or presented only a short summary. The final column points to the expanded README. This audit covers documentation, with experimental limitations retained in the results.

| Requirement | Checkpoint | Current coverage |
| --- | --- | --- |
| 1. Professional introduction | Present | [Opening purpose and investigation example](../README.md#executive-summary) |
| 2. Project positioning | Present | [Saved workbench and local runtime](../README.md#executive-summary) |
| 3. Industry problem | Present | [Retroactive ownership corrections](../README.md#executive-summary) |
| 4. Engineering achievements | Partial | [Implementation and test links](../README.md#engineering-achievements) |
| 5. Actual benchmark summary | Present | [Retrieval counts and paired comparison](../README.md#measured-results) |
| 6. Feature explanations | Present | [Task walkthroughs for each workspace](../README.md#workspaces-and-screenshots) |
| 7. All workspace screenshots | Partial | [Seven inline captures with descriptive alt text](../README.md#workspaces-and-screenshots) |
| 8. Architecture diagram | Present | [Local engine, benchmark and static deployment](../README.md#system-architecture) |
| 9. Data flow diagram | Linked | [Ingestion through validation](../README.md#data-flow) |
| 10. Graph schema | Linked | [Entity relationships, record fields and identity rules](../README.md#graph-schema) |
| 11. Temporal semantics | Linked | [Two dates, interval boundaries and six cases](../README.md#temporal-semantics) |
| 12. Execution sequence | Linked | [Client, store and optional model interactions](../README.md#execution-sequence) |
| 13. Technology stack rationale | Partial | [Stack choices and frontend trade-offs](../README.md#engineering-decisions) |
| 14. Repository structure | Present | [Linked directories](../README.md#repository-map) |
| 15. Hardware requirements | Present | [Measured workstation and CPU-only paths](../README.md#fresh-workstation) |
| 16. Fresh-workstation setup | Present | [Locked dependency installation](../README.md#fresh-workstation) |
| 17. Configuration reference | Partial | [Defaults, limits and environment variables](../README.md#configuration-reference) |
| 18. Quick-start guide | Present | [Seed, query, serve and inspect](../README.md#quick-start) |
| 19. Runnable SDK example | Present | [Temporary database and source-span assertion](../README.md#python-sdk) |
| 20. CLI reference and examples | Partial | [All subcommands and a separate database walkthrough](../README.md#cli-reference) |
| 21. API request and response examples | Present | [Endpoint table, ingestion and disputed response](../README.md#api-examples) |
| 22. Dataset provenance and licensing | Present | [Pinned artifact, terms and corpus sources](../README.md#data-and-model-provenance) |
| 23. Model cards | Linked | [Roles, quantization, licenses and digest links](../README.md#data-and-model-provenance) |
| 24. Extraction methodology | Partial | [Grammar and validated line selection](../README.md#extraction-and-entity-resolution) |
| 25. Entity resolution methodology | Partial | [Normalization, ambiguity and reversibility](../README.md#extraction-and-entity-resolution) |
| 26. Retrieval algorithms | Partial | [Method table and graph construction](../README.md#retrieval-algorithms) |
| 27. Temporal reasoning | Linked | [Historical dispute and correction replay](../README.md#temporal-semantics) |
| 28. Evaluation methodology | Partial | [Sampling, budgets, labels and failure handling](../README.md#evaluation-and-statistics) |
| 29. Statistical procedures | Partial | [Bootstrap groups, threshold and uncertainty](../README.md#evaluation-and-statistics) |
| 30. Evidence-derived benchmark charts | Partial | [Retrieval coverage and answer quality](../README.md#measured-results) |
| 31. Ablation results | Partial | [Ranking removal and EvalForge decision](../README.md#retrieval-by-question-type) |
| 32. Negative results | Present | [Joint exact match, invalid outputs and grounding failure](../README.md#local-answer-generation) |
| 33. Performance and resources | Linked | [Timings, scope, storage and peak memory](../README.md#performance-and-resources) |
| 34. Security boundaries | Present | [Untrusted input, model limits and local trust](../README.md#verification-and-security) |
| 35. Testing and verification | Partial | [Checks, browser outcomes and gaps](../README.md#verification-and-security) |
| 36. Complete reproduction instructions | Partial | [Offline verification, fresh runs and media](../README.md#reproduce-the-evidence) |
| 37. Troubleshooting | Partial | [Symptoms and concrete checks](../README.md#troubleshooting) |
| 38. Engineering decisions and alternatives | Partial | [JavaScript and Canvas rationale, React and TypeScript trade-offs](../README.md#native-javascript-and-canvas) |
| 39. Known limitations and prioritized roadmap | Partial | [Explicit scope limits and ordered next steps](../README.md#prioritized-roadmap) |
| 40. Documentation index, license and contribution | Present | [Topic index, license and contribution links](../README.md#documentation-and-contribution) |

## Publication checks

The public Pages build was checked in Chrome against the five committed files under `web/`. The nine Playwright checks passed using the repository subdirectory as the base for relative navigation. The hosted check covered the five requested viewport sizes, seven desktop axe scans and the mobile list. All seven workspace routes fit the page width at 1440 × 900 and 390 × 844. Mobile navigation and wide tables use horizontal scrolling within their own containers.

The [verification workflow](../.github/workflows/verify.yml) checks the engine, browser, dependency advisories and repository history. The [Pages workflow](../.github/workflows/pages.yml) publishes the static workbench. The documentation revision leaves the application, frozen results and experiment configuration intact.
