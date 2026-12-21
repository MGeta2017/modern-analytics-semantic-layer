# Running on Snowflake

The project runs on DuckDB so anyone can clone it and build it with no
account. The model SQL deliberately uses portable constructs (standard
casts, `case`, aggregates, joins) so moving to Snowflake is mostly a
profile change:

1. Install the Snowflake adapter: `pip install dbt-snowflake`.
2. Uncomment the `prod` output in `profiles.yml` and set the
   `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, and `SNOWFLAKE_PASSWORD`
   environment variables. Never commit credentials.
3. Run `dbt build --target prod`.

Notes for a real deployment:

- Seeds would be replaced by landed source tables (EHR encounters,
  claims feeds); staging models would read from `source()` definitions
  instead of seed refs.
- Schema names (`raw`, `staging`, `intermediate`, `marts`, `snapshots`)
  map directly to Snowflake schemas, and the same layering supports
  dev/test/prod databases promoted through GitHub Actions.
- The patient-responsibility and coverage definitions carry over
  unchanged; they are business definitions, not warehouse features.
- Real patient data would additionally need access controls, masking,
  and audit logging in Snowflake. This repo's data is synthetic
  (see `docs/data-source.md`), so none of that is configured here.

## Concrete migration diff

| DuckDB construct (this repo) | Snowflake equivalent | What changes |
| --- | --- | --- |
| `cast(x as varchar/double/date)` | same casts | nothing |
| `date '1900-01-01'`, `interval 30 day` | `dateadd(day, -30, ...)` or same interval syntax | interval arithmetic spelling |
| `nullif(cast(x as varchar), '')` | same | nothing |
| seeds (`raw_*` CSV) | landed source tables via `source()` | staging refs only |
| `delete+insert` incremental | `merge` incremental strategy | one config line in `fct_claims` |
| schemas `raw/staging/marts` | same schema names per database | profile `database`/`warehouse`/`role` |
| `qualify row_number() ...` (if added) | `qualify` supported natively | nothing |
| `try_cast` (if added) | `try_cast` supported | nothing |

No model logic changes: definitions live in dbt, not warehouse features.
