# Operator source catalog

Start with [examples/catalog.json](../examples/catalog.json). The workspace ships six built-in aliases plus any approved entries supplied at startup. Use one catalog per state directory. A change to an alias changes what a replay reads. Preserve old catalogs and verify fingerprints. External sources are optional. All integrations are for synthetic test data.

```sh
python -m reconai workspace --catalog examples/catalog.json
```

Use Jobs to create a named comparison between file-source and file-target. The other three example entries are operator-disabled. Copy the catalog outside source control, configure only endpoints you own, then set enabled to true for those aliases and restart. The UI can temporarily disable approved aliases. It cannot override operator-disabled ones.

Each entry declares currency USD, the start and exclusive end of a single closed window, and a watermark at or beyond its end. Check the manifests against upstream first. An assertion in a catalog does not prove the extract is complete. Out-of-window events or incompatible columns block comparison. The four fields in order are event_id, occurred_at, category and amount. See [contract](API.md).

| Adapter | Configuration and checks |
| --- | --- |
| csv, parquet | Local paths relative to the process working directory. Exact schema and text columns. Parquet input is staged as a local temporary copy. |
| duckdb | An existing trusted database file and a lowercase base table in main. Use four VARCHAR fields. The connection is read-only, with external access disabled and a five-second interrupt timer. |
| postgres | Install `python -m pip install -r requirements-postgres.txt`. Set RECONAI_PG_DSN outside the application using your secret manager, with verified TLS for remote connections. Use a dedicated non-owner login with CONNECT, USAGE on public and SELECT only on one ordinary, non-inherited snapshot table. No views, RLS-filtered subsets or partitioned parents. The reader rejects common write privileges, uses a read-only repeatable-read transaction, server cursor, bounded rows and statement timeout. The disposable [CI fixture](../tests/postgres.sql) also tests rejection. |
| rest | Set RECONAI_FEED_URL to a complete approved HTTPS URL. Plain HTTP is limited to literal loopback addresses. A single GET expects a 200 application/json array of four-key objects with text or null values. No query string, credentials, redirects, paging or automatic retries. Operator is responsible for the destination and completeness. |

A database or REST adapter hashes its canonical CSV serialization in received order. Row order changes can change fingerprints without changing reconciliation. File adapters hash the original bytes.

An optional pipeline_log is a trusted local UTF-8 file up to 16 KiB. One code per line. Recognized codes are retry, late_arrival, mapping_change and partial_export. Unknown text is discarded. The classifier does not inspect unstructured logs.

## Adding a reader

Use the [adapter exercise](../tests/test_contributor.py) as a minimal compatibility test. Extend Source.kind and READERS in [connectors.py](../reconai/connectors.py). Validate locations during catalog parsing. Expose only public metadata. Return a Snapshot through records with normalized text or an explicit parse call. Add tests for authorization, size limits, omitted keys, empty data, timeout and malformed rows. Never accept payload SQL, connection strings or runtime endpoint overrides through HTTP. Document the license and resource budget before enabling a new adapter.
