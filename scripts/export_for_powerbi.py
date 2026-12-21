#!/usr/bin/env python3
"""Export the eight dbt marts Power BI expects to CSV files.

Default (and the only path CI uses): copy each table out of DuckDB,
qualified with the schema dbt actually builds into. profiles.yml sets no
target schema, so dbt's default schema is ``main`` and the marts'
``+schema: marts`` in dbt_project.yml lands them in ``main_marts`` --
``main_marts.dim_patient``, not bare ``dim_patient``.

There is no silent seed fallback. If the DuckDB file is missing, the
duckdb package is not installed, or any of the eight tables is missing,
this script prints the database error and exits non-zero without writing
CSVs. Rebuilding from the committed seeds happens only when explicitly
requested with ``--seeds-only`` (standard library only, for use before
dbt is installed; dim_patient.effective_from is the seed updated_at on
that path because the SCD2 snapshot only exists after ``dbt build``).

Exports (powerbi/data/<table>.csv): dim_patient, dim_provider,
dim_payer, dim_condition, fct_encounters, fct_claims, fct_conditions,
mart_daily_encounters. Condition codes stay text end to end, and
fct_conditions rows match a visit by encounter_id (a condition's
start_date can differ from the encounter date).

Power BI side: the report's ``DataFolder`` parameter defaults to
``Embedded``, so the published file opens on its embedded data with no
CSV folder needed. To refresh from these CSVs instead, run ``dbt build``
then this script, set ``DataFolder`` to the absolute path of the folder
holding the eight CSVs (for example ``C:\\healthcare-analytics\\powerbi\\data``),
and Refresh; set it back to ``Embedded`` to return to the embedded copy.

Usage:
    python3 scripts/export_for_powerbi.py [--out powerbi/data]
    python3 scripts/export_for_powerbi.py --seeds-only   # explicit opt-in
"""

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# dbt default target schema "main" + marts "+schema: marts" (dbt_project.yml).
MARTS_SCHEMA = "main_marts"
TABLES = [
    "dim_patient",
    "dim_provider",
    "dim_payer",
    "dim_condition",
    "fct_encounters",
    "fct_claims",
    "fct_conditions",
    "mart_daily_encounters",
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
    try:
        import duckdb
    except ImportError as exc:
        raise RuntimeError(
            f"the duckdb Python package is not installed ({exc}); "
            "install requirements.txt, or pass --seeds-only to rebuild "
            "from seeds explicitly") from exc

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        existing = {r[0] for r in con.execute(
            "select table_name from information_schema.tables "
            "where table_schema = ?", [MARTS_SCHEMA]).fetchall()}
        missing = [t for t in TABLES if t not in existing]
        if missing:
            qualified = ", ".join(f"{MARTS_SCHEMA}.{t}" for t in missing)
            raise RuntimeError(
                f"missing tables in {db_path.name}: {qualified} "
                "(run `dbt build` first)")
        # All eight tables verified before any CSV is written, so a failed
        # export never leaves a half-updated powerbi/data folder behind.
        for table in TABLES:
            target = (out_dir / f"{table}.csv").as_posix().replace("'", "''")
            # dim_patient.effective_from is a snapshot timestamp; Power
            # Query types it as a date, matching the --seeds-only output.
            select = (
                "select * replace (cast(effective_from as date) "
                f"as effective_from) from {MARTS_SCHEMA}.{table}"
                if table == "dim_patient"
                else f"select * from {MARTS_SCHEMA}.{table}")
            con.execute(
                f"copy ({select} order by all) "
                f"to '{target}' (header, delimiter ',')")
            count = con.execute(
                f"select count(*) from {MARTS_SCHEMA}.{table}").fetchone()[0]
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

    # Match the dbt fct_claims encounter_class logic so the seeds-only
    # export has the same schema as the DuckDB export: assign the class
    # only when patient + provider + service date matches exactly one
    # distinct encounter class.
    classes_by_key = {}
    for e in fct_encounters:
        key = (e["patient_id"], e["provider_id"], e["encounter_date"])
        classes_by_key.setdefault(key, set()).add(e["encounter_class"])

    def claim_encounter_class(c):
        key = (c["patient_id"], c["provider_id"], c["service_date"][:10])
        classes = classes_by_key.get(key, set())
        if len(classes) == 1:
            return next(iter(classes))
        if len(classes) > 1:
            return "multiple_encounter_classes"
        return "unmatched"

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
        "encounter_class": claim_encounter_class(c),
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

    dim_condition = [
        {"condition_code": code, "condition_description": desc}
        for code, desc in sorted({(c["condition_code"], c["condition_description"].strip())
                                  for c in conditions}, key=lambda x: x[1])
    ]
    fct_conditions = [{
        "condition_id": c["condition_id"],
        "patient_id": c["patient_id"],
        "encounter_id": c["encounter_id"],
        "condition_code": c["condition_code"],
        "start_date": c["start_date"][:10],
        "stop_date": c["stop_date"][:10],
    } for c in conditions]

    return {
        "dim_patient": dim_patient,
        "dim_provider": dim_provider,
        "dim_payer": dim_payer,
        "fct_encounters": fct_encounters,
        "fct_claims": fct_claims,
        "mart_daily_encounters": mart_daily,
        "dim_condition": dim_condition,
        "fct_conditions": fct_conditions,
    }


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default=str(ROOT / "powerbi" / "data"),
                        help="output folder (default: powerbi/data)")
    parser.add_argument("--db", default=str(ROOT / "dev.duckdb"),
                        help="DuckDB file from dbt build (default: dev.duckdb)")
    parser.add_argument("--seeds-only", action="store_true",
                        help="explicitly rebuild from the committed seeds "
                             "instead of DuckDB (never used as a fallback)")
    args = parser.parse_args()

    out_dir = Path(args.out)
    db_path = Path(args.db)

    if args.seeds_only:
        out_dir.mkdir(parents=True, exist_ok=True)
        marts = build_from_seeds(ROOT / "seeds")
        for table in TABLES:
            rows = marts[table]
            write_csv(out_dir / f"{table}.csv", list(rows[0].keys()), rows)
        print(f"Exported {len(TABLES)} tables from seeds (--seeds-only) "
              f"to {out_dir}")
        return 0

    if not db_path.exists():
        print(f"error: DuckDB database not found: {db_path}\n"
              "Run `dbt build` first so the main_marts tables exist, or "
              "pass --seeds-only to rebuild from seeds explicitly. "
              "No CSVs were written.", file=sys.stderr)
        return 1

    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        export_from_duckdb(db_path, out_dir)
    except Exception as exc:
        print(f"error: DuckDB export failed: {exc}\n"
              "No seed fallback was used. Fix the database error above "
              "(usually: run `dbt build`), or pass --seeds-only to "
              "rebuild from seeds explicitly.", file=sys.stderr)
        return 1
    print(f"Exported {len(TABLES)} tables from DuckDB ({MARTS_SCHEMA}) "
          f"in {db_path.name} to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
