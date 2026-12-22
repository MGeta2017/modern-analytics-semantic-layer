"""Run from the repo root after dbt build. Uses a private DuckDB copy."""
from pathlib import Path
import shutil
import subprocess
import tempfile

import duckdb


def test_late_claim():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name in ['dbt_project.yml', 'profiles.yml', 'dev.duckdb']:
            shutil.copy(name, root)
        for name in ['models', 'seeds', 'macros', 'snapshots', 'dbt_packages']:
            if Path(name).is_dir():
                shutil.copytree(name, root / name)
        db = str(root / 'dev.duckdb')
        totals = """select count(*), count(distinct claim_id),
                    round(sum(outstanding_amount), 2) from main_marts.fct_claims"""
        with duckdb.connect(db) as con:
            n, distinct_ids, total = con.execute(totals).fetchone()
            assert n == distinct_ids
            key, amount, age = con.execute("""
                select claim_id, outstanding_amount,
                       max(service_date) over () - service_date
                from main_marts.fct_claims
                where outstanding_amount is not null
                order by service_date, claim_id limit 1
            """).fetchone()
            assert age > 30
            con.execute("""update main_raw.raw_claims
                           set outstanding_amount = outstanding_amount + 1
                           where claim_id = ?""", [key])
        for run in ('correction', 'replay'):
            subprocess.run(['dbt', 'run', '--profiles-dir', '.', '--select',
                            'fct_claims'], cwd=root, check=True)
            with duckdb.connect(db) as con:
                assert con.execute(totals).fetchone() == (n, n, round(total + 1, 2))
                values = con.execute("""select outstanding_amount from main_marts.fct_claims
                                        where claim_id = ?""", [key]).fetchall()
                assert values == [(amount + 1,)]
                print(run, age, n, total, values, flush=True)


if __name__ == '__main__':
    test_late_claim()
