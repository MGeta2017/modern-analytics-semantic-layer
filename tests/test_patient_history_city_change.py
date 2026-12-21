#!/usr/bin/env python3
"""Prove a patient city change with no new visit reaches the SCD2 history.

Why this exists: the source ``updated_at`` is derived from each patient's
last encounter date (scripts/download_data.py), so a timestamp-strategy
snapshot misses an attribute change that happens without a new encounter
-- updated_at does not move. snap_patients therefore uses dbt's check
strategy on patient attributes (snapshots/_snapshots.yml). This script is
the regression test for that decision; a plain dbt data test cannot
exercise it, because it needs two snapshot runs with a source change in
between.

What it does, entirely in a temporary copy of the project (the real
seeds and dev.duckdb are never touched):

1. ``dbt build`` on the committed seeds.
2. Change one patient's city in the copied raw_patients seed, leaving
   ``updated_at`` byte-for-byte identical and adding no encounter.
3. ``dbt build`` again.
4. Assert the patient now has two history rows: the old city closed
   (effective_to set, is_current false) and the new city current, with
   exactly one current row -- and that every patient still has exactly
   one current row and no duplicate history versions.

Run it with the project's venv (or any environment with dbt + duckdb):

    .venv/bin/python tests/test_patient_history_city_change.py

Set DBT_BIN to point at a specific dbt executable. Exits non-zero and
prints the failing assertion if the change is not captured. CI runs it
after the main build (see .github/workflows/dbt-ci.yml).
"""

import csv
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEW_CITY = "Testville"


def find_dbt():
    env = os.environ.get("DBT_BIN")
    if env:
        return env
    venv_dbt = ROOT / ".venv" / "bin" / "dbt"
    if venv_dbt.exists():
        return str(venv_dbt)
    found = shutil.which("dbt")
    if found:
        return found
    raise SystemExit(
        "error: dbt not found; install requirements.txt into .venv "
        "or set DBT_BIN")


def dbt_build(dbt, project_dir):
    result = subprocess.run(
        [dbt, "build", "--profiles-dir", "."],
        cwd=project_dir, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stdout[-4000:], file=sys.stderr)
        print(result.stderr[-4000:], file=sys.stderr)
        raise SystemExit(f"error: dbt build failed in {project_dir}")


def main():
    dbt = find_dbt()
    try:
        import duckdb
    except ImportError as exc:
        raise SystemExit(
            f"error: duckdb package not installed ({exc}); "
            "run with the project venv") from exc

    with tempfile.TemporaryDirectory(prefix="patient-history-test-") as tmp:
        project = Path(tmp) / "project"
        project.mkdir()
        for name in ("dbt_project.yml", "profiles.yml"):
            shutil.copy2(ROOT / name, project / name)
        for name in ("models", "seeds", "snapshots", "tests", "analyses"):
            if (ROOT / name).exists():
                shutil.copytree(ROOT / name, project / name)

        dbt_build(dbt, project)

        # Change one patient's city only: updated_at and every encounter
        # stay exactly as they were.
        seed = project / "seeds" / "raw_patients.csv"
        with seed.open(newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            fieldnames = reader.fieldnames
            rows = list(reader)
        patient = rows[0]
        patient_id, old_city = patient["patient_id"], patient["city"]
        assert old_city != NEW_CITY, "pick a different test city"
        patient["city"] = NEW_CITY
        with seed.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        print(f"patient {patient_id}: city {old_city!r} -> {NEW_CITY!r}, "
              f"updated_at unchanged ({patient['updated_at']}), "
              "no new encounter")

        dbt_build(dbt, project)

        con = duckdb.connect(str(project / "dev.duckdb"), read_only=True)
        try:
            history = con.execute(
                "select city, effective_from, effective_to, is_current "
                "from main_marts.dim_patient_history "
                "where patient_id = ? order by effective_from",
                [patient_id]).fetchall()
            no_or_dup_current = con.execute(
                "select count(*) from ("
                "  select p.patient_id from main_staging.stg_patients p "
                "  left join main_marts.dim_patient_history h "
                "    on h.patient_id = p.patient_id and h.is_current "
                "  group by p.patient_id "
                "  having count(h.patient_id) <> 1)").fetchone()[0]
            duplicate_versions = con.execute(
                "select count(*) from ("
                "  select patient_id, effective_from "
                "  from main_marts.dim_patient_history "
                "  group by patient_id, effective_from "
                "  having count(*) > 1)").fetchone()[0]
        finally:
            con.close()

    print(f"history rows for patient: {history}")
    assert len(history) == 2, (
        f"expected 2 history rows after a city change with no new "
        f"visit, got {len(history)} -- the snapshot missed the change")
    (city1, _from1, to1, current1), (city2, _from2, to2, current2) = history
    assert (city1, current1) == (old_city, False) and to1 is not None, history
    assert (city2, current2) == (NEW_CITY, True) and to2 is None, history
    assert no_or_dup_current == 0, (
        f"{no_or_dup_current} patients without exactly one current row")
    assert duplicate_versions == 0, (
        f"{duplicate_versions} duplicate history versions")
    print("PASS: city change without a new visit captured as a new "
          "current history row; old row closed; exactly one current "
          "row per patient; no duplicate versions.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
