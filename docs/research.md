# Research register

NexusGraph asks whether bounded graph traversal improves complete evidence retrieval against an iterative text baseline on identical candidate sets. This is a focused engineering comparison. The cited systems motivate choices and their published scores are outside the comparison.

| Primary source and revision | Implementation and license | Design implication and limits |
| --- | --- | --- |
| [From Local to Global v2](https://arxiv.org/abs/2404.16130v2) | [Microsoft GraphRAG](https://github.com/microsoft/graphrag), MIT | Community summaries suit corpus-wide synthesis. NexusGraph prioritizes exact passage provenance for local multi-hop questions and avoids community summary indexing overhead. |
| [LightRAG v3](https://arxiv.org/abs/2410.05779v3) | [HKUDS LightRAG](https://github.com/HKUDS/LightRAG), MIT | Combine entity/relationship retrieval with passage ranking. Its summary and keyword indexes differ from the bounded traversal evaluated here. |
| [HippoRAG 2](https://arxiv.org/abs/2502.14802) | [OSU HippoRAG](https://github.com/OSU-NLP-Group/HippoRAG) | Passage and entity links offer associative retrieval. Personalized PageRank is a plausible follow-up to bounded traversal. |
| [Zep paper](https://arxiv.org/abs/2501.13956) | [Graphiti](https://github.com/getzep/graphiti), Apache-2.0 | Represent when a claim applies separately from when its source enters the record. Preserve old evidence and compare as-of snapshots. |
| [Neo4j property graph model](https://neo4j.com/blog/developer/describing-property-graph-data-model/), [Operations Manual](https://neo4j.com/docs/operations-manual/current/installation/requirements/) | Neo4j Community, GPLv3 | Stable typed vertices and indexed directed assertions fit SQLite at bounded scale. The separate JVM, heap and page cache add operational cost alongside local inference. No comparative Neo4j runtime measurement is available. |
| [Fellegi–Sunter guide](https://github.com/moj-analytical-services/splink/blob/master/docs/topic_guides/theory/fellegi_sunter.md) | Splink | Independent attributes can corroborate identity. Use explicit typed alias rules and abstain on ambiguous candidates. Similarity alone is weak evidence. |
| [IRCoT, ACL 2023](https://aclanthology.org/2023.acl-long.557/) | Published method | Retrieve again using a bridge cue from an initial passage. A text-only iterative comparator tests whether graph structure adds value beyond a second search. |
| [PROV-DM, W3C Recommendation](https://www.w3.org/TR/2013/REC-prov-dm-20130430/) | W3C Recommendation | Preserve source versions, activities, and exact evidence derivation. The schema borrows the distinction without claiming formal PROV conformance. |
| [ALCE, EMNLP 2023](https://aclanthology.org/2023.emnlp-main.398/) | Published method | Separate answer accuracy and citation support. Exact-span validation is narrower than semantic entailment. |

Paper revisions above identify the reviewed papers. GitHub reported these repository revisions during the research pass.

| Repository | Revision | Reported license |
| --- | --- | --- |
| [Microsoft GraphRAG](https://github.com/microsoft/graphrag/tree/9f837908c0cac04e3673f52db5f64800ac1cadb9) | `9f837908c0cac04e3673f52db5f64800ac1cadb9` | MIT |
| [LightRAG](https://github.com/HKUDS/LightRAG/tree/b0ca8a0e2af907561d347cca3b789fed0900b97f) | `b0ca8a0e2af907561d347cca3b789fed0900b97f` | MIT |
| [HippoRAG](https://github.com/OSU-NLP-Group/HippoRAG/tree/d5c8329422e0a0b834a15874545cb6a74b4f9b26) | `d5c8329422e0a0b834a15874545cb6a74b4f9b26` | MIT |
| [Graphiti](https://github.com/getzep/graphiti/tree/25279ec4ce3bb15c31adfd3bcd4f37093de8c099) | `25279ec4ce3bb15c31adfd3bcd4f37093de8c099` | Apache-2.0 |
| [Splink](https://github.com/moj-analytical-services/splink/tree/0f7d6296c8d6678675f9d25cabd5d194476159b8) | `0f7d6296c8d6678675f9d25cabd5d194476159b8` | MIT |
| [HotpotQA](https://github.com/hotpotqa/hotpot/tree/3635853403a8735609ee997664e1528f4480762a) | `3635853403a8735609ee997664e1528f4480762a` | Apache-2.0 code |
| [2WikiMultiHopQA](https://github.com/Alab-NII/2wikimultihop/tree/13800e5be57df1b4040b9b1588c6c811779e69e9) | `13800e5be57df1b4040b9b1588c6c811779e69e9` | Apache-2.0 code |
| [MuSiQue](https://github.com/stonybrooknlp/musique/tree/922ac98f19a201998dbdae6d7f2887a5258dbdeb) | `922ac98f19a201998dbdae6d7f2887a5258dbdeb` | CC BY 4.0 |

## Benchmark selection

- [HotpotQA](https://hotpotqa.github.io/) publishes a 44 MB labeled distractor development JSON under CC BY-SA 4.0. Labels identify title and zero-based sentence index. Each case has its provided candidate articles. Use this split for a candidate-restricted study, keeping downloads out of the repository. [Official dataset and scorer](https://github.com/hotpotqa/hotpot)
- [2WikiMultiHopQA](https://github.com/Alab-NII/2wikimultihop) offers separate data archives and reasoning annotations. The code repository lists Apache-2.0. Wikipedia source and dataset redistribution terms require separate review. Archive bytes and split payloads were outside the selected run.
- [MuSiQue](https://github.com/stonybrooknlp/musique) lists CC BY 4.0 and discusses overlap with its seed QA datasets. Its composed questions and answerability pairs make it a useful follow-up. Archive bytes and split payloads were outside the selected run.

Pretraining exposure to Wikipedia and benchmark material may inflate apparent answer performance. Candidate retrieval measures ranking under supplied candidates. It does not estimate performance over open Wikipedia.

## Workbench references

- [Neo4j Bloom](https://neo4j.com/docs/bloom-user-guide/current/) uses a searchable graph scene and focused exploration. NexusGraph puts a typed search and bounded expansion on the graph toolbar.
- [Linkurious](https://doc.linkurious.com/user-manual/latest/timeline/) puts time filters near the investigation. NexusGraph places date controls beside graph selection and provides a separate claim history.
- Kumu's attached reference demonstrates colored communities and a readable network legend. NexusGraph uses type-coded shapes and a synchronized list.
- The attached Gotham reference pairs relationships with a properties inspector and timeline. NexusGraph keeps a source passage one action away from a selected claim.

A light analytical console and a dark investigation canvas were considered. The light console makes lengthy source passages and tables easier to scan. The dark canvas provides graph contrast while the inspector and navigation retain a paper-like reading surface.
