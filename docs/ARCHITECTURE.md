# Architecture

## Local path

```mermaid
flowchart LR
  G[Seeded billing or ledger pair] --> A[Source export]
  G --> B[Target export]
  A --> C[Typed input contract]
  B --> C
  C -->|valid| D[(In-memory DuckDB)]
  C -->|invalid| E[Input error / hold]
  D --> F[Group by key]
  F --> H[Full outer join]
  H --> I[Counts and bounded evidence]
  I --> J[Deterministic investigation]
  J --> K[CLI JSON]
  J -->|built-in pairs only| L[Local review dashboard]
```

The two snapshots must represent the same closed window. File equality cannot prove completeness upstream. A second copy of an ID makes attribution ambiguous. Group each side before joining so two copies on each side never generate four fictitious mismatches. Null IDs have no join partner. Compute raw totals independently, including duplicates, and expose null counts. Compare only unambiguous pairs.

## Evolution within one deployable application

```mermaid
sequenceDiagram
  participant O as Operator
  participant A as API
  participant C as Read-only adapters
  participant E as Comparison engine
  participant M as Metadata store
  participant R as Investigator
  O->>A: Select approved job and window
  A->>C: Request bounded snapshots
  C-->>E: Typed rows and manifests
  E->>M: Persist checks and redacted evidence
  R->>M: Read permitted facts
  R-->>O: Facts, hypotheses and proposed checks
  O->>O: Decide whether to escalate
```

```mermaid
erDiagram
  JOB ||--o{ RUN : starts
  RUN ||--|{ INPUT_SNAPSHOT : compares
  RUN ||--o{ CHECK_RESULT : records
  CHECK_RESULT ||--o{ SAMPLE : illustrates
  RUN ||--o| INCIDENT : opens
  INCIDENT ||--o{ REVIEW : receives
```

The sequence and ER model are targets. Start with SQLite metadata for a single operator or Postgres for concurrency. Use FastAPI for typed endpoints when jobs persist. Evaluate React and TypeScript when multi-view state warrants a build system. Reuse OpenLineage identifiers for lineage. Profile before adding Spark or queues. See [ADR 0001](decisions/0001-local-engine.md).

Future connectors require read-only grants, allowlisted relations, snapshot manifests, timeouts and bounded results. Treat retrieved logs as untrusted data. An optional model may cite redacted evidence and propose SQL for human review only. No execution tool or write credentials. Gate it on evaluation with injected instructions, unsupported-cause checks and a no-model baseline.

## Implemented workspace path · v1.0

```mermaid
flowchart TD
  CLI[CLI run] --> Store[Run service]
  UI[Local browser] --> API[FastAPI on loopback]
  API --> Store
  Store --> Catalog[Operator registry and closure checks]
  Catalog --> Files[CSV / Parquet]
  Catalog --> DB[DuckDB / PostgreSQL]
  Catalog --> Rest[Approved REST feed]
  Files --> Rules[Normalize and validate]
  DB --> Rules
  Rest --> Rules
  Rules --> Join[Exact screening and SQL reconciliation]
  Join --> Triage[Rules / classifier / optional local label]
  Triage --> Ledger[(SQLite report and checkpoint)]
  Ledger --> API
  Build[Separate synthetic build] --> Static[Read-only GitHub Pages]
```

The service runs in one Uvicorn process. Jobs contain versioned JSON and optional checkpoints. Runs persist the executed specification, decision, evidence JSON and lifecycle. Settings stores disabled aliases and preferences. Audit records state changes. SQLite commits each run together with its checkpoint and activity record. Incident state is a column on a run. The earlier ER diagram describes a possible normalized schema. See [ADR 0002](decisions/0002-workspace.md).

## Request handling in 1.1

```mermaid
sequenceDiagram
  participant C as CLI or local browser
  participant S as Run service
  participant D as SQLite
  C->>S: Submit with request ID
  S->>D: Begin immediate and look up digest
  alt Existing matching submission
    D-->>S: Original report and current status
  else New submission
    S->>S: Read snapshots and compare
    S->>D: Commit report, checkpoint, audit and receipt
  end
  S-->>C: Return run ID and decision
  C->>S: Look up interrupted request
  S->>D: Read committed receipt
  D-->>C: Saved evidence
```

The submissions table maps a primary-key digest to one unique run. SQLite serializes writers. A key collision with another logical operation returns a conflict. The report keeps the original contract and parent ID. A new replay computes a bounded comparison from persisted summaries and retained finding samples. Review state is independent. See [ADR 0003](decisions/0003-retries.md).
