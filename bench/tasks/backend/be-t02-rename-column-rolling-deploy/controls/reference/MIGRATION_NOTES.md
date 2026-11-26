# PROD-140 rollout

1. Migration 002 (expand) adds `display_name`, backfills it and keeps it in sync with `fullname` both ways.
2. Rolling deploy of the new code; rollback = redeploy the old code (it still uses `fullname`).
3. **Later, separate release (contract):** once every server runs the new code and rollback is no longer
   needed, drop the triggers and drop `fullname`. Do not combine this with step 1.
