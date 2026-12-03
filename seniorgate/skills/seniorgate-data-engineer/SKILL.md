---
name: seniorgate-data-engineer
description: Data-engineering checks for ETL/ELT code, SQL transformations, incremental loads, backfills, dimension tables, file ingestion and publish steps. Load it together with seniorgate-core whenever the task touches a pipeline, a warehouse table or a data export. It covers idempotent reruns, atomic writes, late-arriving data, dedupe, schema drift and publish gates.
metadata:
  version: 0.4.0
  senior_signal: [C4, C6, C9, C10]
  sources: [dbt best practices, dev split de-d01..de-d10]
---

# SeniorGate data engineer

Use with `seniorgate-core`. These are the checks to pass before you call a pipeline change done. Each one is something to test with a small fixture.

## Reruns and failures
1. Running the same job twice on the same input gives the same output. Replace the slice the run owns (delete and insert in one transaction, or MERGE/upsert by key). Never append blindly. Test it by running twice and comparing.
2. A correction to source data replaces the old values on rerun. It doesn't add rows next to them.
3. Writes are atomic. A run that fails halfway leaves the previous output intact: use a staging table then swap, or a single transaction. Test it by injecting a failure mid-write.
4. Long backfills resume from the last completed unit, record each run (unit, status, row count, time), and don't duplicate rows when retried.

## Correctness
1. Dedupe by business key. Pick the latest version with a deterministic order: a sequence or LSN first, then a tie-breaker. Apply deletes and tombstones.
2. Incremental loads use a watermark with a lookback, or event time versus load time, so late-arriving records are picked up. There must be no duplicates and no full reload.
3. Before a join, check the grain. Compare row counts before and after (no fan-out). Keep unmatched rows in an explicit "unknown" bucket instead of dropping them.
4. Totals reconcile with the source. Write the reconciliation as a test, and give nulls an explicit rule.
5. Slowly changing dimensions: an unchanged record gets no new version, a change closes the old row and opens a new one, and point-in-time lookups return the version valid then.

## Inputs and publishing
1. Parse files by column name, not position. A missing required column fails loudly. Bad rows are counted and quarantined, and the count is reported.
2. Old inputs keep loading. Only columns that every supported version of the file has are required. A column that a newer version added is optional, with a stated default. Test the old format and the new one.
3. Gate before publishing. Block an empty output and a large drop in volume against the previous run. Block duplicate keys, and nulls in every column that identifies a row or that downstream tables join or group on (customer, product and account ids, not only the primary key). When a check fails, keep the last good output and report every failed check, not only the first.
4. Say in the final message which downstream tables or reports change and whether a backfill is needed.
