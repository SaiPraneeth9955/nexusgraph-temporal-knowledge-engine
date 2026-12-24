# Dataset and model cards

## HotpotQA

The primary corpus is the [HotpotQA distractor validation split](https://huggingface.co/datasets/hotpotqa/hotpot_qa/tree/1908d6afbbead072334abe2965f91bd2709910ab/distractor). The upstream [project](https://hotpotqa.github.io/) documents a CC BY-SA 4.0 data license. The pinned mirror Parquet is 27,452,575 bytes with 7,405 records, verified locally. It stores question, ID, answer, difficulty, type, indexed supporting facts and candidate title/sentence arrays. The university download host failed DNS in the execution environment. The mirror uses fixed bytes, verified by the [cohort manifest](../evidence/hotpot-cohort.json). Use the acquisition command to fetch the data locally. The repository carries measurement rows and case IDs.

Comparison questions and bridge questions are scored separately. Subject overlap with pretraining, and exposure to the benchmark itself, are unknown. These results concern the supplied distractor candidate articles only.

## Meridian Systems

Meridian Systems is an original fictional operations corpus under the repository license. Markdown sources describe ownership, roles, regions, service dependencies, disputed statements and corrections. [Corpus manifest](../data/meridian/manifest.json) · [Frozen temporal, resolution and chain reference](../data/meridian/reference.json)

The compact typed syntax makes provenance mechanically testable. It is useful for temporal verification and demonstrations. It does not estimate extraction quality on unconstrained enterprise text.

## Local model configurations

| Model | Runtime build | Role and source |
| --- | --- | --- |
| Nomic Embed Text | Ollama latest digest `0a109f422b47e3a30ba2b10eca18548e944e8a23073ee3f3e947efcf3c45e59f`, F16, 768-dimensional embeddings | Dense retrieval, differentiated query/document prefixes. [Upstream model](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5), Apache-2.0 |
| Qwen3 4B | Ollama `qwen3:4b` digest `359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`, Q4_K_M | Structured extraction and extractive QA. [Upstream model](https://huggingface.co/Qwen/Qwen3-4B), Apache-2.0 |
| Qwen2.5-Coder 3B | Ollama `qwen2.5-coder:3b` digest `f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225`, Q4_K_M | Development comparator. [Upstream model](https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct), Qwen Research License |

Generation uses temperature zero, seed 6419, a 3,072-token runtime context and a bounded output. The default disables thinking where the model supports it. The schema requires an answer plus exact citations or a null answer. A generation failure is counted and never replaced with a deterministic answer. Ollama tags can move. Compare digests with the recorded values for reproduction.
