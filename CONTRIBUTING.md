# Contributing

Start with the [pilot](docs/case-study/README.md) and [local setup](docs/SETUP.md). Reproduce an issue with two tiny synthetic snapshots. Open an issue describing expected and observed decisions. For a new rule explain how it treats duplicates, nulls and empty batches.

Create a branch such as `fix/offset-validation`. Add a failing test, implement the smallest correction and follow the [test guide](docs/TESTING.md). Update documentation and include the exact commands and outcomes in a pull request. Link the issue and state any change to JSON, exit codes or permissions.

Keep dependencies minimal and MIT-compatible. Only submit work you may distribute under the project license. Follow the [conduct policy](CODE_OF_CONDUCT.md).

## First contribution

Try `python -m pytest -q tests/test_contributor.py` and read [the adapter guide](docs/CONNECTORS.md). Add a synthetic invalid-row case or implement a reader using the canonical contract. Use an isolated branch and include the expected decision in the PR. Do not push generated state, virtual environments or real logs.

Maintainers should first triage incorrect passes, data exposure and input corruption. Reproduce reported issues with the smallest synthetic fixture, label the affected subsystem, agree on acceptance checks and link the milestone. Route sensitive reports privately. Require passing CI, a compatibility note and updated docs before merging. Publish new versions only after the [release checklist](docs/release/README.md).
