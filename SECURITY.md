# Security policy · 1.0

This product is a local training workspace. Use trusted synthetic data only. Never expose either HTTP server to an untrusted network or shared machine. Any local process able to connect can read the reports and obtain a write token. The token protects browser requests across origins. It does not authenticate a user. The public demo contains static synthetic files only.

| Risk | Controls and residual responsibilities |
| --- | --- |
| Browser and resource abuse | Host and same-origin checks, process token, bounded write requests, one writer, 60 writes per minute, CSP, loopback publishing. No multi-tenant isolation. |
| Untrusted queries and server-side requests | Operator catalog, strict aliases and identifiers, fixed SQL, external access disabled in comparison, approved REST endpoint without redirects. Catalog authors control network destinations. Use an egress allowlist for any deployment. |
| Data leakage | Connection settings are never returned by the API. SQLite includes sample values, IDs, fingerprints and review history. Keep state, reports and backups private and outside Git. No encryption at rest is provided. |
| Malformed inputs | Bounded row counts and input size. Compressed files or large database fields may expand in memory. Only ingest trusted exports. Socket timeouts do not bound an entire slow transfer. |
| Prompt injection | Only enumerated finding and log codes reach model selection. Only allowlisted playbooks can be returned. No tool executes SQL or writes upstream. Independently verify hypotheses. |
| Dependency and source integrity | CI runs checks, secret scanning and a runtime audit. Pin direct dependencies. Recheck transitive packages, image digest and license notices before redistributing binaries. |

Report sensitive issues using GitHub private vulnerability reporting if available, otherwise request a private contact via a minimal issue without details. Provide the revision, affected component, impact and synthetic reproduction privately. Do not publish secrets, exploit details or real records. Maintainers coordinate fixes and disclosure.
