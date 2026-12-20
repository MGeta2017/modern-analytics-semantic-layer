# Data source and license

## Source

The data in `seeds/` is a sampled, de-identified slice of the Kaggle
dataset **"100 Sample Synthetic Patient Records"**:

- Kaggle: https://www.kaggle.com/datasets/vishnukiranmaragani/100-sample-synthetic-patient-records
- Generated with **Synthea™**, the open-source synthetic patient generator
  from The MITRE Corporation: https://synthetichealth.github.io/synthea/

Synthea records are **fully synthetic** — they model fictional patients and
contain **no real PHI** and no real people, providers, or transactions.
MITRE states the data is free from cost, privacy, and security
restrictions and can be used without restriction for secondary uses in
academia, research, industry, and government. The Kaggle listing's license
field reads "Other (specified in description)", and its description carries
that same Synthea statement plus the citation request below. This project
is a non-commercial portfolio/learning project and credits the source here
and in the README.

Please cite Synthea as requested by MITRE:

> Walonoski J, Kramer M, Nichols J, Quina A, Moesel C, Hall D, Duffett C,
> Dube K, Thomas T, et al. Synthea: An approach, method, and software
> mechanism for generating synthetic patients and the synthetic electronic
> health care record. *Journal of the American Medical Informatics
> Association*. 2018;25(3):230–238. https://doi.org/10.1093/jamia/ocx079

## What was changed (sampling and de-identification)

`scripts/download_data.py` downloads the dataset from Kaggle's public API
endpoint (no account or credentials needed) and rebuilds the seeds. It:

1. Keeps encounters, conditions, and claims from **2016-01-01 onward**
   (the source patients have lifetime histories starting decades earlier),
   plus the patients, providers, organizations, and payers they reference.
2. **Drops direct identifiers** even though the patients are fictional:
   names, SSN, passport, driver's licence, street address, ZIP code,
   latitude/longitude, phone numbers, and exact birth/death dates
   (only birth/death **year** is kept).
3. Slims claims to the columns the models use and derives
   `outstanding_amount` from the three source outstanding columns.
4. Writes a daily date spine covering the sampled encounter range.

The raw Kaggle ZIP is never committed (see `.gitignore`); only the sampled,
de-identified seed CSVs are in the repo, so `dbt build` works offline and
in CI without downloading anything.

## Sample size

113 synthetic patients, 5,769 encounters, 3,482 condition records,
13,167 claims, 219 providers, 219 organizations, and 10 payers
(encounters/claims from 2016-01-01; see `scripts/download_data.py`).
