# Contributing

Start with the [pilot](docs/case-study/README.md) and [local setup](docs/SETUP.md). Reproduce an issue with two tiny synthetic snapshots. Open an issue describing expected and observed decisions. For a new rule explain how it treats duplicates, nulls and empty batches.

Create a branch such as `fix/offset-validation`. Add a failing test, implement the smallest correction and follow the [test guide](docs/TESTING.md). Update documentation and include the exact commands and outcomes in a pull request. Link the issue and state any change to JSON, exit codes or permissions.

Keep dependencies minimal and MIT-compatible. Only submit work you may distribute under the project license. Follow the [conduct policy](CODE_OF_CONDUCT.md).
