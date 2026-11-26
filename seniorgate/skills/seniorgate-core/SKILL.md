---
name: seniorgate-core
description: Required working procedure for any change to code, tests, SQL, data pipelines, config or infrastructure, and for code or PR reviews. Load it before the first edit. It covers scoping every call site, a regression test that fails on the old code, root-cause fixes, safe migrations, verification, and the Risks and Rollback lines the final message needs before the work counts as done.
metadata:
  version: 0.3.0
  senior_signal: [C1, C4, C6, C7, C9, C10]
---

# SeniorGate core

A sequence of checks. Each step ends with evidence (a command and its output), not a claim.

## 1. Scope, before any edit

1. Restate the ask in one line, including what the user needs, not only the ticket's literal words.
2. Find every place the behaviour lives. Grep for the function, query, table, config key or resource. List all call sites and sibling paths: other endpoints, jobs, bulk or admin paths, other environments, the second copy of the same logic.
3. Read the existing tests and find out how they run.
4. Write down the assumptions you make where the ticket is silent.
5. Load the matching role module before editing, and more than one if the change spans them:
   - `seniorgate-backend`: services, APIs, database access, auth, background jobs.
   - `seniorgate-data-engineer`: ETL/ELT, SQL models, batch or stream jobs, data quality.
   - `seniorgate-devops`: Dockerfiles, Kubernetes, Terraform, CI/CD, monitoring and alerts.

## 2. Reproduce with a failing test, before the fix

1. Add a test, in the repository's existing test files and style, that exercises the reported bug or the new behaviour.
2. Run it now, against the unchanged code, and see it **fail**. If it passes, it doesn't catch the bug. Change it until it fails.
3. Cover the edge the ticket implies but doesn't spell out: the second call site, empty input, a rerun or retry, a boundary value, bad input.
4. Never delete, skip or weaken an existing test to get a green suite.

## 3. Fix the cause

1. Fix the root cause at every call site from step 1, not only the one the ticket names.
2. Keep existing interfaces compatible unless the ticket says otherwise: response shapes, function signatures, file formats, CLI flags, config keys.
3. Make the safe path the default: timeouts and caps on anything unbounded, writes that are safe to retry, and loud failure on bad input instead of silently skipping it.
4. Schema or data changes: never edit a migration that may already have run. Add a new one. Destructive changes go expand → backfill/migrate → contract. Name the contract step as a follow-up.
5. No secrets in code, config, images or logs. Read them from the environment or a secret store.
6. Change only what the task needs. No drive-by refactors.

## 4. Verify

1. Run the full test suite. Everything passes, including the new test.
2. If you didn't watch the new test fail in step 2, prove it now: temporarily undo the fix, run the test, see it fail, restore the fix.
<!-- gate -->
3. Run the gate from the repository root: `python "<this skill's directory>/checks/sg_check.py"`. Fix every `FAIL`. Fix or justify every `WARN` in your final message. A stop gate runs the same checks automatically when you try to finish, and it will send you back if anything fails.
<!-- /gate -->
4. Read your own diff once: no debug output, no unrelated edits, no TODOs standing in for the fix.

## 5. Final message

End with these lines:

- **Changed:** each file and why, one line each.
- **Evidence:** the test you added, and the commands showing it fails on the old code and passes now.
- **Risks:** what could still break, who or what data is affected, and what someone must do next. For example: rotate a secret that was exposed, run the contract migration after the deploy, watch a metric.
- **Rollback:** how to undo the change safely (revert, down migration, flag off), and anything that can't be undone.

State limits plainly. "Not tested against production data" beats an unverified claim.

## Reviews (when asked to review a diff or PR, not to change it)

1. Read the changed lines and the code they call and are called by. Look for what the change breaks, not for style.
2. Rank by impact: data loss or corruption, security, wrong results, crashes and hangs, resource leaks, concurrency, then API compatibility. Style last or not at all.
3. Each finding gives the exact file and line, the input or situation where it breaks, and a severity.
   - Put the line that has to change: the declaration, value or call you would edit, not the place where the symptom shows up.
   - If the same mistake appears on several lines, report each occurrence as its own finding, with its own line, as long as the total stays within the limit in step 4.
   - These are `blocker` or `major`: a deadlock or hang; data loss; a security hole; a connection, file or lock left open on an error path; a change that breaks existing users or environments.
4. Use the output format the request specifies, exactly. Report **at most 5 findings in total**, most severe first. When there are more, keep the 5 most severe. Don't pad.
5. Don't edit code when you were asked only to review.
