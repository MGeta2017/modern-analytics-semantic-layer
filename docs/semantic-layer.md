# Semantic layer

Metric definitions live in `models/marts/_semantic.yml` using dbt's
MetricFlow semantic model format, so every BI tool computes the same
numbers from the same definitions instead of re-deriving them.

## Measures

| Measure | Definition |
| --- | --- |
| `total_claim_cost` | Sum of encounter total claim cost |
| `payer_coverage` | Sum of the amount covered by the payer |
| `patient_responsibility` | Sum of total claim cost minus payer coverage |
| `encounter_count` | Count of encounters |

## Metrics

| Metric | Definition |
| --- | --- |
| `total_encounter_cost` | Total claim cost across encounters |
| `total_encounters` | Count of encounters |
| `average_cost_per_encounter` | Total claim cost divided by encounter count |
| `total_payer_coverage` | Total amount covered by payers |
| `payer_coverage_rate` | Payer coverage divided by total claim cost |

Dimensions available for slicing: `encounter_date` (day grain),
`encounter_class`, `payer_name`, and `payer_ownership`, plus the
`patient` and `provider` entities for joining to dimension attributes.

## Why define metrics here

When cost and coverage logic lives in dashboard files, two dashboards
eventually disagree and nobody knows which is right. Defining it once,
next to the models and tests that produce it, means a definition change
is a reviewed code change with CI behind it. Power BI (or any BI tool)
then consumes the marts and metric definitions rather than reinventing
them.
