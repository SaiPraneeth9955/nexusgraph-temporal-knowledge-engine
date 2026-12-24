# Technical interview guide

**How do you determine the value of the graph?** Compare on identical candidate passages, labels and evidence budgets. Use iterative text as a multi-step baseline and lexical plus dense as a strong competitor. Explain the marginal effect beyond the strongest retrieval baseline and present both complete-chain and sentence-level outcomes.

**How does a correction differ from a change in ownership?** A change has an effective interval. A correction enters the source record later and can alter the current picture of an earlier day. Replay July before and after the August correction in Temporal Atlas.

**What keeps an entity merge safe?** Typed alias matching requires an unambiguous configured mapping. Similarity only suggests review candidates. Source identities and correction history remain available, which makes a mistaken merge reversible.

**What does citation validation prove?** It verifies the returned quote exists in retrieved evidence and that the answer is an exact span in at least one quote. It does not prove that the evidence entails the final answer or that every hop was supported.

**Why SQLite?** Indexed adjacency and transactions support reproducible local use without a dedicated graph service. A larger deployment would require phase-specific profiling and could justify an external graph database or persisted sparse/dense indexes.

**What experiment comes next?** Evaluate the same graph contribution on a full-corpus setting, use a stronger model-based iterative baseline and annotate citation entailment. Compare CPU and GPU budgets against the resulting chain coverage.

## Résumé bullets

- Built a Python and SQLite temporal knowledge engine that retains exact source spans, resolves typed entities, and replays conflicting and retracted claims across valid and recorded dates.
- Designed a reproducible HotpotQA retrieval study across 384 held-out candidate-restricted questions. Graph-plus-text retrieved complete support on 70.3% versus 69.8% for lexical-plus-dense retrieval.
- Implemented a seven-workspace evidence UI with bounded graph navigation, historical filtering and source inspection. Verified keyboard workflows and responsive behavior with Playwright and axe in Chrome.
