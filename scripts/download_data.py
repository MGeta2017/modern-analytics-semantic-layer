#!/usr/bin/env python3
"""Download the Kaggle Synthea sample and build de-identified dbt seeds.

Source: "100 Sample Synthetic Patient Records" on Kaggle
(https://www.kaggle.com/datasets/vishnukiranmaragani/100-sample-synthetic-patient-records),
generated with Synthea (The MITRE Corporation). Synthea data is synthetic,
contains no real PHI, and is free from privacy/security restrictions; see
docs/data-source.md for the citation.

The public Kaggle API endpoint below needs no account or credentials.
Only a 2016+ slice is kept, and direct identifiers (names, SSN, passport,
driver's licence, street address, ZIP, lat/lon, exact birth/death dates)
are dropped before anything is written to seeds/.
"""

import argparse
import csv
import io
import sys
import urllib.request
import zipfile
from datetime import date, timedelta
from pathlib import Path

KAGGLE_URL = (
    "https://www.kaggle.com/api/v1/datasets/download/"
    "vishnukiranmaragani/100-sample-synthetic-patient-records"
)
START_DATE = "2016-01-01"
ROOT = Path(__file__).resolve().parent.parent
SEEDS = ROOT / "seeds"


def read_csv(archive, name):
    with archive.open(name) as fh:
        return list(csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8", newline="")))


def write_seed(name, fieldnames, rows):
    path = SEEDS / name
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{name}: {len(rows)} rows")
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-zip", help="Use a local copy of the Kaggle ZIP instead of downloading")
    args = parser.parse_args()

    if args.input_zip:
        archive = zipfile.ZipFile(args.input_zip)
    else:
        print(f"Downloading {KAGGLE_URL} ...")
        request = urllib.request.Request(KAGGLE_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=180) as response:
            archive = zipfile.ZipFile(io.BytesIO(response.read()))

    patients = read_csv(archive, "patients.csv")
    encounters = [r for r in read_csv(archive, "encounters.csv") if r["START"] >= START_DATE]
    encounter_ids = {r["Id"] for r in encounters}
    conditions = [r for r in read_csv(archive, "conditions.csv") if r["ENCOUNTER"] in encounter_ids]
    claims = [r for r in read_csv(archive, "claims.csv") if (r["SERVICEDATE"] or "") >= START_DATE]
    providers = read_csv(archive, "providers.csv")
    organizations = read_csv(archive, "organizations.csv")
    payers = read_csv(archive, "payers.csv")

    last_encounter = {}
    for row in encounters:
        last_encounter[row["PATIENT"]] = max(last_encounter.get(row["PATIENT"], ""), row["START"])

    SEEDS.mkdir(exist_ok=True)
    counts = {}

    counts["patients"] = write_seed(
        "raw_patients.csv",
        ["patient_id", "birth_year", "death_year", "is_deceased", "marital_status",
         "race", "ethnicity", "gender", "city", "state", "county",
         "healthcare_expenses", "healthcare_coverage", "income", "updated_at"],
        [
            {
                "patient_id": r["Id"],
                "birth_year": r["BIRTHDATE"][:4],
                "death_year": r["DEATHDATE"][:4],
                "is_deceased": str(bool(r["DEATHDATE"])).lower(),
                "marital_status": r["MARITAL"],
                "race": r["RACE"],
                "ethnicity": r["ETHNICITY"],
                "gender": r["GENDER"],
                "city": r["CITY"],
                "state": r["STATE"],
                "county": r["COUNTY"],
                "healthcare_expenses": r["HEALTHCARE_EXPENSES"],
                "healthcare_coverage": r["HEALTHCARE_COVERAGE"],
                "income": r["INCOME"],
                "updated_at": last_encounter.get(r["Id"], START_DATE + "T00:00:00").replace("Z", ""),
            }
            for r in sorted(patients, key=lambda x: x["Id"])
        ],
    )

    used_providers = {r["PROVIDER"] for r in encounters} | {r["PROVIDERID"] for r in claims}
    counts["providers"] = write_seed(
        "raw_providers.csv",
        ["provider_id", "organization_id", "gender", "specialty", "city", "state"],
        [
            {"provider_id": r["Id"], "organization_id": r["ORGANIZATION"],
             "gender": r["GENDER"], "specialty": r["SPECIALITY"].title(),
             "city": r["CITY"], "state": r["STATE"]}
            for r in sorted(providers, key=lambda x: x["Id"]) if r["Id"] in used_providers
        ],
    )

    used_orgs = {r["ORGANIZATION"] for r in encounters}
    counts["organizations"] = write_seed(
        "raw_organizations.csv",
        ["organization_id", "organization_name", "city", "state"],
        [
            {"organization_id": r["Id"], "organization_name": r["NAME"],
             "city": r["CITY"], "state": r["STATE"]}
            for r in sorted(organizations, key=lambda x: x["Id"]) if r["Id"] in used_orgs
        ],
    )

    counts["payers"] = write_seed(
        "raw_payers.csv",
        ["payer_id", "payer_name", "ownership"],
        [
            {"payer_id": r["Id"], "payer_name": r["NAME"], "ownership": r["OWNERSHIP"].title()}
            for r in sorted(payers, key=lambda x: x["Id"])
        ],
    )

    counts["encounters"] = write_seed(
        "raw_encounters.csv",
        ["encounter_id", "patient_id", "organization_id", "provider_id", "payer_id",
         "start_at", "stop_at", "encounter_class", "encounter_code",
         "encounter_description", "base_encounter_cost", "total_claim_cost",
         "payer_coverage", "reason_code", "reason_description"],
        [
            {"encounter_id": r["Id"], "patient_id": r["PATIENT"],
             "organization_id": r["ORGANIZATION"], "provider_id": r["PROVIDER"],
             "payer_id": r["PAYER"], "start_at": r["START"].replace("Z", ""),
             "stop_at": r["STOP"].replace("Z", ""),
             "encounter_class": r["ENCOUNTERCLASS"], "encounter_code": r["CODE"],
             "encounter_description": r["DESCRIPTION"],
             "base_encounter_cost": r["BASE_ENCOUNTER_COST"],
             "total_claim_cost": r["TOTAL_CLAIM_COST"],
             "payer_coverage": r["PAYER_COVERAGE"],
             "reason_code": r["REASONCODE"], "reason_description": r["REASONDESCRIPTION"]}
            for r in sorted(encounters, key=lambda x: (x["START"], x["Id"]))
        ],
    )

    counts["conditions"] = write_seed(
        "raw_conditions.csv",
        ["condition_id", "patient_id", "encounter_id", "start_date", "stop_date",
         "condition_code", "condition_description"],
        [
            {"condition_id": i + 1, "patient_id": r["PATIENT"],
             "encounter_id": r["ENCOUNTER"], "start_date": r["START"],
             "stop_date": r["STOP"], "condition_code": r["CODE"],
             "condition_description": r["DESCRIPTION"]}
            for i, r in enumerate(sorted(conditions, key=lambda x: (x["START"], x["PATIENT"], x["CODE"])))
        ],
    )

    def outstanding(r):
        return round(sum(float(r[c] or 0) for c in
                         ("OUTSTANDING1", "OUTSTANDING2", "OUTSTANDINGP")), 2)

    counts["claims"] = write_seed(
        "raw_claims.csv",
        ["claim_id", "patient_id", "provider_id", "primary_payer_id",
         "diagnosis_code", "service_date", "status", "outstanding_amount", "claim_type"],
        [
            {"claim_id": r["Id"], "patient_id": r["PATIENTID"],
             "provider_id": r["PROVIDERID"], "primary_payer_id": r["PRIMARYPATIENTINSURANCEID"],
             "diagnosis_code": r["DIAGNOSIS1"],
             "service_date": r["SERVICEDATE"].replace("Z", ""),
             "status": r["STATUS1"], "outstanding_amount": outstanding(r),
             "claim_type": r["HEALTHCARECLAIMTYPEID1"]}
            for r in sorted(claims, key=lambda x: (x["SERVICEDATE"], x["Id"]))
        ],
    )

    first = date.fromisoformat(START_DATE)
    last = date.fromisoformat(max(r["START"][:10] for r in encounters))
    spine = [{"date_day": (first + timedelta(days=i)).isoformat()}
             for i in range((last - first).days + 1)]
    counts["date_spine"] = write_seed("raw_date_spine.csv", ["date_day"], spine)

    print("Done:", counts)
    return 0


if __name__ == "__main__":
    sys.exit(main())
