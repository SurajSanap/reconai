# ADR 0001 · Local comparison first

Accepted for the proof of concept.

Two closed exports fit on a laptop. Use Python for input contracts, deterministic generation and CLI orchestration, and DuckDB for exact decimals, typed timestamps, grouping and full joins. SQL makes the decision auditable by a migration team. A single process avoids a persistent database and network credentials. Keep comparison independent from presentation.

Alternatives considered include a dbt audit when both relations already live together, DVT for supported upstream sources and Spark for larger partitions. Provisioning these for an offline exercise adds setup. Revisit after profiling realistic partitions. A local success says little about snapshot isolation across two live systems.

Consequence — explicitly bound accepted inputs, reject ambiguous precision and keep raw values out of public endpoints. A read-only synthetic viewer can consume precomputed reports. Durable history, authenticated APIs and worker isolation need separate decisions.
