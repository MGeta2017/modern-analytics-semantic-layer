-- Lifetime (sampled-window) utilization and cost per patient.
select
    patients.patient_id,
    patients.gender,
    patients.race,
    patients.ethnicity,
    patients.is_deceased,
    coalesce(summary.total_encounters, 0) as total_encounters,
    coalesce(summary.inpatient_encounters, 0) as inpatient_encounters,
    coalesce(summary.emergency_encounters, 0) as emergency_encounters,
    coalesce(summary.distinct_providers, 0) as distinct_providers,
    summary.first_encounter_date,
    summary.last_encounter_date,
    coalesce(summary.total_claim_cost, 0) as total_claim_cost,
    coalesce(summary.payer_coverage, 0) as payer_coverage,
    coalesce(summary.patient_responsibility, 0) as patient_responsibility
from {{ ref('dim_patient') }} as patients
left join {{ ref('int_patient_summary') }} as summary
    on patients.patient_id = summary.patient_id
