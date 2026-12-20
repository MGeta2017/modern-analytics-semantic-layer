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
