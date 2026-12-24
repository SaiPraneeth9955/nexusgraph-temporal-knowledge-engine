# Evaluation protocol

Freeze split selection before calculating any candidate scores. HotpotQA distractor is the target population. Use the official development split from the version-pinned Hugging Face mirror and record its Parquet SHA-256. Rank within individual supplied candidate sets. Index candidate titles and sentences only. Labels enter scoring after retrieval. Graphs derive from document structure and literal cross-title mention, without answer or support labels.

## Sampling and decisions

Use SHA-256 keyed ordering with seed 6419. Reserve 48 development questions and 384 held-out questions if sufficient eligible examples exist. Exclude duplicate normalized questions and reject near-duplicate questions across development and held-out using token Jaccard at 0.8. Keep identical candidate-title sets together and enforce disjoint candidate titles between development and the held-out cohort. Commit the resulting question IDs and label fingerprint before reading scores. At 384 cases, an independent bounded binary rate has a worst-case normal 95% half-width of about five percentage points. Shared source titles can widen uncertainty. Sample counts are design targets.

## Equal budgets

Rank sentences with BM25, local Nomic embeddings, reciprocal rank fusion, iterative text expansion, a bounded title-mention graph, and graph plus lexical-dense fusion. Use 8 sentences and at most 4,000 evidence characters per arm. Iterative retrieval selects one bridge candidate from top text results and searches again. The graph starts at up to three query-relevant titles and traverses up to two hops. Algorithm and thresholds are fixed prior to held-out results.

Primary outcome is complete supporting-fact coverage. Compare graph plus text against iterative text using a paired difference and cluster bootstrap keyed by the alphabetically first gold supporting article title. This grouping may miss shared titles elsewhere in a question. Treat a five-percentage-point gain and a lower 95% interval endpoint above zero as evidence of practical retrieval benefit in this setting. Report evidence precision, recall, F1, first support reciprocal rank, latency, and breakdown by question type. Retrieval metrics exclude answer generation. Model experiments record tool failures, validation status, answer EM/F1 and joint metrics separately where executed. Failed questions stay in denominators. Limit local model use to one model resident at a time and bound context and output.

The fictional corpus is fixture-based verification. Report it on its own with independently written expected temporal answers, relationship labels and resolution pairs. The corpus illustrates functional behavior and supplies no external-validity estimate.
