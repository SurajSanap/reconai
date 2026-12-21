# Discovery notes · 21 December 2026

Decision to make — can a migration engineer reproduce a failed billing cutover on a laptop and hand a reviewer enough evidence to challenge the result? This is desk research and a simulated engagement. We have no interviews, market-size estimate or performance comparison. Read each scope boundary as applying to the linked feature and version.

| Prior art and licensing | What we can learn | Implication for the pilot |
| --- | --- | --- |
| [GX Core](https://github.com/great-expectations/great_expectations) (Apache-2.0) | [Multi-source expectations](https://docs.greatexpectations.io/docs/core/customize_expectations/define_a_multi_source_expectation/) compare query results with a match threshold. That feature documents a 200-row limit per result. | Check every accepted key, then limit examples. Include a failure beyond row 200 in tests. |
| [Soda Core](https://github.com/sodadata/soda-core) | YAML contracts support local CLI and Python verification. The [main branch license](https://github.com/sodadata/soda-core/blob/main/LICENSE) is Elastic License 2.0 with restrictions on hosted offerings. Verify the selected package and tag separately. | Keep our rule contract small and independent. Do not bundle Soda. |
| [dbt Core](https://github.com/dbt-labs/dbt-core) (Apache-2.0) | [Data tests](https://docs.getdbt.com/reference/resource-properties/data-tests) check uniqueness and nulls. [Audit Helper](https://github.com/dbt-labs/dbt-audit-helper) also classifies row differences between relations. | A team working entirely inside dbt should test those macros first. Our workflow starts from two exports without a dbt project. |
| [Datafold](https://www.datafold.com/blog/how-to-diff-your-data-during-a-data-migration/) | Existing commercial migration diffs, including [key inference](https://docs.datafold.com/classic/deployment-testing/configuration/primary-key). Its separate MIT [data-diff repository](https://github.com/datafold/data-diff) was archived in May 2024. | A cross-database diff alone is weak positioning. Make ambiguous keys and the final approval decision explicit. Do not depend on that archived CLI. |
| [Monte Carlo](https://docs.getmontecarlo.com/docs/azure-sql-database) (vendor service) | Its Azure SQL integration describes volume anomalies, custom SQL validation and lineage. Coverage depends on the integration and permissions. | Volume alerts help triage. Reproduce a failure where volume stays constant. |
| [OpenLineage](https://github.com/OpenLineage/OpenLineage) (Apache-2.0) | Run, job and dataset metadata can carry [quality metrics](https://openlineage.io/docs/spec/facets/dataset-facets/data_quality_metrics/). Producers must actually emit these events. | Preserve input identities and counts for a later adapter. Lineage alone cannot establish equality. |
| [Elementary](https://github.com/elementary-data/elementary) (Apache-2.0 OSS CLI, separate Cloud offering) | The CLI works with the dbt package for reporting and alerts. | Borrow the reviewable report workflow. Avoid requiring a warehouse for the exercise. |
| [Databricks Lakeflow](https://docs.databricks.com/aws/en/ldp/expectations) (managed feature) | Row predicates can warn, drop rows or fail updates. [Labs DQX](https://github.com/databrickslabs/dqx/blob/main/LICENSE) has its own Databricks service scope. | Count dropped rows on both sides. Keep Spark integration optional. |
| [Google Data Validation Tool](https://github.com/GoogleCloudPlatform/professional-services-data-validator) | Already supports heterogeneous migrations, aggregates and row checks. Its README excludes FileSystem connections from row validation. | Compare against DVT when the pilot moves to live databases. For now focus on exact file-to-file evidence. |

License notes concern the linked artifacts only. Hosted product terms are separate. The implementation is original, with [MIT-licensed DuckDB](https://github.com/duckdb/duckdb/blob/main/LICENSE) as its runtime dependency. Recheck licenses and notices on changes.

## Evidence behind the design

* [Schelter et al., Automating large-scale data quality verification](https://www.amazon.science/publications/automating-large-scale-data-quality-verification) motivates aggregating metrics efficiently. We will measure before adopting distributed execution.
* [dbt community migration account](https://discourse.getdbt.com/t/how-to-not-lose-your-mind-when-auditing-data-part-ii/612) describes repeated manual audits. A separate [thread on ignoring columns](https://discourse.getdbt.com/t/ignoring-the-columns-while-comparing-two-models/8219) suggests a need to specify comparable fields. Never silently drop unfamiliar fields.
* [DuckDB issue 11411](https://github.com/duckdb/duckdb/issues/11411) illustrates why leading zeros mean different things to different users. Preserve identifiers as strings.

## Opportunity to test

Bundle a deterministic telecom incident, full key checks, exact financial arithmetic and a portable evidence report that works offline. The test is whether an engineer can explain why equal totals failed and identify the next safe query faster than with the team's SQL checklist. Run a timed crossover study with equivalent unseen incidents before claiming improvement. A dbt or DVT adapter may be the better product if most pilot users already operate one of those stacks.

## Name check

The requested GitHub slug was available under the owner's account. [Another ReconAI](https://github.com/Tahzib-12/recon-ai) addresses financial reconciliation and [a separate reconai CLI](https://github.com/rumenjordanov/reconai) uses the name in security. Use ReconAI as a working title with the data reliability descriptor. Review branding, trademarks and package names before distribution. No clearance or exclusivity is implied.
