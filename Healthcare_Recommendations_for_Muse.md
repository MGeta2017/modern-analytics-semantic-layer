# Healthcare Utilization & Financial Analytics

Hi Muse,

Please use `HealthcareAnalyticsupdate(1).pbix` as the final design for my [healthcare analytics project](https://github.com/MGeta2017/modern-analytics-semantic-layer). Keep the original intact and make any fixes in a working copy.

I want someone looking at my portfolio to be able to follow a number from the dashboard back to the data. For example, inpatient visits accounted for just 1% of encounters but 13.1% of total cost in this sample. A reviewer should be able to explore that finding and look up a visit to see its charges and linked conditions.

## Keep the three pages

1. **Executive Overview** shows visits, costs, payer coverage, and the patient’s share.
2. **Utilization & Payer Analysis** compares visit types and payers and includes the encounter register.
3. **Encounter Details** lets someone search by encounter ID and review the visit, charges, and linked conditions.

Please keep the layout, page navigation, search, and reset buttons. The old bookmarks are gone and the condition lookup is connected. There’s no need to rebuild either or bring back extra pages.

## Fix the filters

On **Executive Overview**, selecting Year currently brings up encounter IDs. All four slicers need their fields corrected.

| Slicer | Field to use |
| --- | --- |
| Year | `dim_date[Year]` |
| Encounter class | `fct_encounters[Encounter class]` |
| Payer type | `dim_payer[Payer type]` |
| Trend metric | `'Trend selection'[Metric]` |

On **Utilization & Payer Analysis**, correct Year and remove the duplicate payer dropdown labeled Metric. Sync only matching year, class, and payer fields. Keep the encounter ID search and visit date local to **Encounter Details**.

Start the trend at Year, label 2026 as partial through June 29, and move the footer inside the canvas on all three pages. Explain that claims follow service date and primary payer. Filtering by encounter class won’t change the claims count.

## Make the data reproducible

- **Power BI export.** The export script misses DuckDB’s `main_marts` schema and falls back to seeds. Qualify the tables, use seeds only when explicitly requested, and report database errors clearly. Keep `DataFolder` set to `Embedded` by default and document how to refresh from the exported CSVs.
- **Condition records.** The PBIX expects eight CSVs. Keep the six shared exports and add `dim_condition` and `fct_conditions` from `stg_conditions`. The prevalence summary can stay separate. Keep condition codes as text and match visits by encounter ID. In 72 records, the condition started on a different date from the visit.
- **[Web dashboard](https://mgeta2017.github.io/modern-analytics-semantic-layer/dashboard.html).** The chart currently starts with the 15 most common conditions overall, so the inpatient view comes up empty. Include all 158 codes, apply filters first, and then rank the top 10. Make the dashboard data easy to regenerate from dbt.
- **Patient history.** Test a change of city without a new visit. The last encounter date can miss that change. Track changes to patient attributes or use a reliable update timestamp. Check for patients with no current history row as well as duplicates.

## Update the README in my voice

Here’s how I’d introduce the project.

> I built this report to explore where healthcare spending goes and how much of it payers cover. I used synthetic Synthea data, modeled visits, claims, and conditions in dbt and DuckDB, and built three Power BI pages. You can start with the overall cost, compare visit types, and look up a single encounter to see what the payer covered and what the patient owed.

Put the live demo and an actual Power BI screenshot near the top. Replace the four older previews with the three final pages. Link the PBIX by its real filename. Only mention a PBIP if the full project is included and opens successfully.

Update the DAX reference from 16 to 32 measures. Explain how the five MetricFlow definitions compare with Power BI’s own calculations. Describe Snowflake as a migration option unless it has been tested.

## Check before sharing

| Sample check | Expected result |
| --- | --- |
| Patients and visits | 113 patients, 102 with visits, 5,769 encounters |
| Claims | 13,167 |
| Encounter cost | $12,447,819.15 |
| Payer coverage | $9,229,561.51, or 74.15% |
| Patient responsibility | $3,218,257.64 |
| Conditions | 3,482 records linked to 2,104 encounters |
| Inpatient | 58 visits, $1,629,844.73 in cost, 29 condition records across 15 visits |
| 2020 and Ambulatory | 271 visits and $530,089.35 in cost |

Run a clean dbt build, generate the docs, and add a GitHub Actions check that all eight exports come from DuckDB. Compare totals by day and patient as well as overall. In Power BI Desktop, try one visit with conditions and one without, then reset the filters.

If you can’t open Power BI Desktop, flag the click tests and screenshots as pending. Please send me a short summary of what changed, what passed, and what still needs checking. Leave the changes ready for review before publishing.

Thanks,  
Mulugeta
