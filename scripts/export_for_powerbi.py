#!/usr/bin/env python3
"""Export the dbt marts to CSV files that Power BI can import.

Two paths, same output (powerbi/data/<table>.csv):

1. Preferred: if dev.duckdb exists (after `dbt build`) and the duckdb
   Python package is installed, copy each mart table straight out of
   DuckDB. This is exactly what dbt built, snapshot included.
2. Fallback: rebuild the same marts from the committed seeds with the
   standard library only, so the export works before dbt is installed.
   dim_patient.effective_from is the seed updated_at on this path
   (the SCD2 snapshot only exists after dbt build).

Usage:
    python3 scripts/export_for_powerbi.py [--out powerbi/data]
"""

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABLES = [
    "dim_patient",
    "dim_provider",
    "dim_payer",
    "fct_encounters",
    "fct_claims",
    "mart_daily_encounters",
    "mart_condition_prevalence",
]


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_csv(path, fieldnames, rows):
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{path.name}: {len(rows)} rows")


def export_from_duckdb(db_path, out_dir):
    import duckdb

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        existing = {r[0] for r in con.execute(
            "select table_name from information_schema.tables").fetchall()}
        missing = [t for t in TABLES if t not in existing]
        if missing:
            raise RuntimeError(f"missing tables in {db_path.name}: {missing}")
        for table in TABLES:
            target = (out_dir / f"{table}.csv").as_posix().replace("'", "''")
            con.execute(
                f"copy (select * from {table}) to '{target}' (header, delimiter ',')")
            count = con.execute(f"select count(*) from {table}").fetchone()[0]
            print(f"{table}.csv: {count} rows")
    finally:
        con.close()


def money(value):
    return f"{float(value or 0):.2f}"


def build_from_seeds(seeds_dir):
    patients = read_csv(seeds_dir / "raw_patients.csv")
    providers = read_csv(seeds_dir / "raw_providers.csv")
    payers = read_csv(seeds_dir / "raw_payers.csv")
    encounters = read_csv(seeds_dir / "raw_encounters.csv")
    claims = read_csv(seeds_dir / "raw_claims.csv")
    conditions = read_csv(seeds_dir / "raw_conditions.csv")
    payer_by_id = {p["payer_id"]: p for p in payers}

    dim_patient = [{
        "patient_id": p["patient_id"],
        "birth_year": p["birth_year"],
        "death_year": p["death_year"],
        "is_deceased": str(p["is_deceased"]).lower(),
        "marital_status": p["marital_status"].strip(),
        "race": p["race"].strip().lower(),
        "ethnicity": p["ethnicity"].strip().lower(),
        "gender": p["gender"].strip().upper(),
        "city": p["city"].strip(),
        "state": p["state"].strip(),
        "county": p["county"].strip(),
        "income": money(p["income"]),
        "effective_from": p["updated_at"][:10],
    } for p in patients]

    dim_provider = [{
        "provider_id": p["provider_id"],
        "organization_id": p["organization_id"],
        "gender": p["gender"].strip().upper(),
        "specialty": p["specialty"].strip(),
        "city": p["city"].strip(),
        "state": p["state"].strip(),
    } for p in providers]

    dim_payer = [{
        "payer_id": p["payer_id"],
        "payer_name": p["payer_name"].strip(),
        "ownership": p["ownership"].strip(),
    } for p in payers]

    fct_encounters = []
    for e in encounters:
        total = float(e["total_claim_cost"] or 0)
        coverage = float(e["payer_coverage"] or 0)
        payer = payer_by_id.get(e["payer_id"], {})
        fct_encounters.append({
            "encounter_id": e["encounter_id"],
            "patient_id": e["patient_id"],
            "provider_id": e["provider_id"],
            "organization_id": e["organization_id"],
            "payer_id": e["payer_id"],
            "encounter_date": e["start_at"][:10],
            "encounter_class": e["encounter_class"].strip().lower(),
            "encounter_description": e["encounter_description"].strip(),
            "reason_description": e["reason_description"].strip(),
            "payer_name": payer.get("payer_name", "").strip(),
            "payer_ownership": payer.get("ownership", "").strip(),
            "base_encounter_cost": money(e["base_encounter_cost"]),
            "total_claim_cost": money(total),
            "payer_coverage": money(coverage),
            "patient_responsibility": money(total - coverage),
            "coverage_rate": f"{coverage / total:.6f}" if total > 0 else "",
        })

    fct_claims = [{
        "claim_id": c["claim_id"],
        "patient_id": c["patient_id"],
        "provider_id": c["provider_id"],
        "primary_payer_id": c["primary_payer_id"],
        "diagnosis_code": c["diagnosis_code"],
        "service_date": c["service_date"][:10],
        "status": c["status"].strip().upper(),
        "outstanding_amount": money(c["outstanding_amount"]),
        "claim_type": c["claim_type"],
    } for c in claims]

    daily = {}
    for e in fct_encounters:
        key = (e["encounter_date"], e["encounter_class"])
        bucket = daily.setdefault(key, {
            "encounter_date": key[0], "encounter_class": key[1],
            "encounters": 0, "patients_set": set(),
            "total_claim_cost": 0.0, "payer_coverage": 0.0,
            "patient_responsibility": 0.0})
        bucket["encounters"] += 1
        bucket["patients_set"].add(e["patient_id"])
        for field in ("total_claim_cost", "payer_coverage", "patient_responsibility"):
            bucket[field] += float(e[field])
    mart_daily = [{
        "encounter_date": b["encounter_date"],
        "encounter_class": b["encounter_class"],
        "encounters": b["encounters"],
        "patients": len(b["patients_set"]),
        "total_claim_cost": money(b["total_claim_cost"]),
        "payer_coverage": money(b["payer_coverage"]),
        "patient_responsibility": money(b["patient_responsibility"]),
        "average_cost_per_encounter": money(b["total_claim_cost"] / b["encounters"]),
    } for _, b in sorted(daily.items())]

    grouped = {}
    for c in conditions:
        key = (c["condition_code"], c["condition_description"].strip())
        bucket = grouped.setdefault(key, {
            "condition_code": key[0], "condition_description": key[1],
            "condition_records": 0, "patients_set": set(), "encounters_set": set(),
            "first_recorded_date": c["start_date"][:10],
            "last_recorded_date": c["start_date"][:10]})
        bucket["condition_records"] += 1
        bucket["patients_set"].add(c["patient_id"])
        bucket["encounters_set"].add(c["encounter_id"])
        day = c["start_date"][:10]
        bucket["first_recorded_date"] = min(bucket["first_recorded_date"], day)
        bucket["last_recorded_date"] = max(bucket["last_recorded_date"], day)
    mart_conditions = [{
        "condition_code": b["condition_code"],
        "condition_description": b["condition_description"],
        "condition_records": b["condition_records"],
        "patients": len(b["patients_set"]),
        "encounters": len(b["encounters_set"]),
        "first_recorded_date": b["first_recorded_date"],
        "last_recorded_date": b["last_recorded_date"],
    } for b in sorted(grouped.values(),
                       key=lambda b: -b["condition_records"])]

    return {
        "dim_patient": dim_patient,
        "dim_provider": dim_provider,
        "dim_payer": dim_payer,
        "fct_encounters": fct_encounters,
        "fct_claims": fct_claims,
        "mart_daily_encounters": mart_daily,
        "mart_condition_prevalence": mart_conditions,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(ROOT / "powerbi" / "data"),
                        help="output folder (default: powerbi/data)")
    parser.add_argument("--db", default=str(ROOT / "dev.duckdb"),
                        help="DuckDB file from dbt build (default: dev.duckdb)")
    parser.add_argument("--seeds-only", action="store_true",
                        help="skip DuckDB and rebuild from seeds")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    db_path = Path(args.db)

    if not args.seeds_only and db_path.exists():
        try:
            export_from_duckdb(db_path, out_dir)
            print(f"Exported {len(TABLES)} tables from {db_path.name} to {out_dir}")
            return 0
        except Exception as exc:  # duckdb missing or marts not built yet
            print(f"DuckDB export unavailable ({exc}); falling back to seeds.",
                  file=sys.stderr)

    marts = build_from_seeds(ROOT / "seeds")
    for table in TABLES:
        rows = marts[table]
        write_csv(out_dir / f"{table}.csv", list(rows[0].keys()), rows)
    print(f"Exported {len(TABLES)} tables from seeds to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
