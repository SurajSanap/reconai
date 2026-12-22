# Release checklist

1. Start with a clean checkout of the candidate SHA. Reinstall pinned direct dependencies, run pip check, Ruff and both pytest selections in [testing](../TESTING.md). Run the dev audit and scan all tracked files. Inspect release screenshots for personal or sensitive information.
2. Verify the [CI workflow](../../.github/workflows/checks.yml) on Linux with the actual PostgreSQL role test, browser suite, image build and Compose restart. Examine the artifact diff against the approved list of synthetic files.
3. Review the [UAT rehearsal](../case-study/UAT.md), [measurement limits](../TESTING.md) and [security policy](../../SECURITY.md). Record unsupported connectors, actual test environments and unresolved risks.
4. Link the issue, PR and milestone. Publish the tested commit with a semantic version and changelog. Keep the static deployment separate and inspect the live overview and incident after publication.
5. On regression preserve the affected version, roll back via a new commit, repeat the smoke checks and ship a patch version. Never rewrite published history.

Measurements for this release include [benchmark](benchmark.json), [scale](scale.json) and [evaluation](evaluation.json). The release does not include database credentials, customer examples, bundled models or a production service.
