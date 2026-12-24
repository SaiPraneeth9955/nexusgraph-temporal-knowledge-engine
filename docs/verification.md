# Verification

## Executed local checks

| Area | Evidence and scope |
| --- | --- |
| Transactional ingestion | Pytest exercises duplicate submission, restart, failed parsing, recorded-day ordering, tombstones, source offsets, and API contracts. |
| Temporal fixtures | [Machine-readable checks](../evidence/meridian.json) cover ownership transfer, half-open interval boundaries, late revisions, a conflicting claim, and retroactive correction. |
| Retrieval reproducibility | [Frozen IDs](../evidence/hotpot-cohort.json) and [per-case outcomes](../evidence/hotpot-retrieval.json). The evidence verifier recomputes the released retrieval summary and checks source fingerprints. |
| Chrome workbench | Nine Playwright checks in Chrome at 1920×1080, 1440×900, 1280×720, 1024×768 and 390×844. The suite exercises pointer pan and zoom, keyboard selection and focus, source highlighting, evidence export, temporal conflicts, and reduced-motion mode. |
| Accessibility | axe checks the seven desktop workspaces and the mobile entity table. The suite reported no violations for the selected rule tags. No screen reader walkthrough was performed. |
| Lighthouse | Local Chrome reported 88 performance, 100 accessibility, 100 best practices and 100 SEO in one run. Observed lab LCP was about 2.0 seconds and CLS 0.043. This is a controlled browser run. |
| Dependency advisories | npm audit and pip-audit reported no known vulnerabilities after patching media tooling and pytest. Advisory coverage depends on the scanners and the date of execution. |
| Media | [Briefing](demo/briefing.pdf), [captioned demo](demo/nexusgraph.mp4), and [FFprobe report](demo/ffprobe.json). |
| EvalForge | [Pinned SDK gate](../evidence/evalforge-ranking-gate.json) blocked the measured path-ranking ablation. Complete-chain coverage fell 20.57 points from the graph-ranked baseline. Candidate latency was unavailable as an equivalent per-arm measurement, so the latency rule remains in review. |

## Chrome visual walkthrough

1. [Explorer](screenshots/explorer.png). A selected entity retains its source inspector and graph controls. The mobile version stacks the inspector below the graph and scrolls navigation horizontally. [390-pixel capture](screenshots/explorer-390.png)
2. [Reasoning Desk](screenshots/reasoning.png). The fixture answer links its supporting source statements. The [highlighted path](screenshots/path.png) contains the same two assertions.
3. [Dated dispute](screenshots/conflict.png) and [later correction](screenshots/correction.png). Changing the recorded day changes the claim state while keeping the selected effective day intact.
4. [Retrieval comparison](screenshots/retrieval.png) and [Evaluation Bench](screenshots/evaluation.png). Fictional question evidence is visible independently of the HotpotQA results.

Chrome captures and raw viewport sizes are retained in [capture evidence](../evidence/chrome-capture.json). The camera timing measurement samples the interval to a second animation-frame callback after a zoom command. It is a scheduling proxy over thirty iterations on the small Meridian graph. It does not estimate worst-case input-to-paint latency at scale.

## Resource measurements

Thirty repetitions on the fixture measured median wall time of roughly 4.0 ms to read the Markdown inputs, 0.55 ms for in-memory rule extraction, 381 ms to create and ingest a fresh SQLite database, 36 ms to recheck unchanged ingestion, 17 ms to add a source, 4.3 ms for a warm dated graph query, and 14.0 ms for a warm graph retrieval. Database files occupied 126,976 bytes. Python process lifetime peak working set was about 30.5 MiB. File reads can benefit from the operating-system cache even when each database is newly created. [Raw samples](../evidence/resources.json)

On HotpotQA, median BM25 ranking was 1.21 ms, graph construction and ranking 1.90 ms, the iterative second pass 0.61 ms, and dense ranking 6.34 ms. Embedding cache misses took 532 ms per case at the median, with about 75 newly embedded sentences per second across measured model calls. These are stage latencies. Dense ranking excludes embedding, and cached vectors avoid repeat model work. [Retrieval measurements](../evidence/hotpot-retrieval.json) · [Embedding diagnostics](../evidence/hotpot-diagnostics.json)

## Release limitations

The model outputs use extractive constraints. A verified span can still be an incomplete answer or omit a necessary hop. Public release checks cover static evidence and GPU-free deterministic tests. Local model results are recorded as separate experiments.
