# Contributing

Use Python 3.12, uv, Node 24 and the checked-in lockfiles. Run the backend checks, the evidence verifier, the Node checks, and the Playwright tests before opening a change. Add a narrow regression test for altered behavior. Keep raw benchmark text, credentials, local model files and private SQLite databases out of commits.

When changing evaluation, record the cohort and scoring changes before running the comparison. Keep failed cases and report affected outputs. Keep synthetic demonstrations visibly labeled.
