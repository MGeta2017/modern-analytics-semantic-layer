# Healthcare analytics design decisions

## How do we catch corrections to old claims?

A claim can be paid months after the visit. The original model looked back 30 days from the latest service date, so an older claim could keep showing an unpaid balance even after the source changed.

The sample provides one current row per claim and no reliable update timestamp. I kept one row per `claim_id` in [fct_claims](../models/marts/fct_claims.sql). Each incremental run compares the complete reporting rows with the stored rows using SQL `EXCEPT`. dbt replaces changed claims by ID and inserts new ones. This also catches a revised encounter classification when the claim itself hasn't changed.

**Trade-off.** The model reads the full snapshot and recalculates matches on every run. At 13,167 claims, that's a reasonable price for catching corrections of any age. The table shows current balances only. It doesn't track past balances or remove claims that disappear from the source.

## Why leave some encounter classes unresolved?

Claims lack an encounter ID. Joining every possible visit could count a balance twice. I group matches by claim using patient, provider and service date. If all matching visits share one class, I use it. Otherwise I flag multiple classes or no match. Those claims still count toward the total balance.

## What would change at larger scale?

I'd use change data capture with a source sequence number, keep the latest version per claim and merge by ID. I'd also reprocess claims affected by changed encounter keys, handle explicit deletions and advance the checkpoint only after validation. If the source still supplied only snapshots, I'd compare partition checksums first and reconcile totals periodically.

## How I verified the fix

In a temporary DuckDB copy, I increased one balance by $1 without changing its service date, 3,832 days before the latest claim service date. The total rose from $1,014.62 to $1,015.62. A second run left the total unchanged. Both runs retained 13,167 distinct claims.

Run the [regression test](../tests/test_late_claim.py) from the project root with the default DuckDB profile.

```bash
dbt build --profiles-dir .
python tests/test_late_claim.py
```
