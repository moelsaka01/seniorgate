---
name: seniorgate-core
description: Required working procedure for code or PR reviews and for any change to code, tests, SQL, data pipelines, config or infrastructure. For a review it gives how to find the real defect, rate severity and anchor each finding to the line to edit. For a change it covers scoping every call site, a regression test that fails on the old code, root-cause fixes, safe migrations, verification, and the Risks and Rollback lines the final message needs. Load it before the first edit or the first finding.
metadata:
  version: 0.4.0
  senior_signal: [C1, C4, C6, C7, C9, C10]
---

# SeniorGate core

Two modes. Reviewing a diff or PR without changing it: do **Review** below. Changing code: do **Change** (steps 1 to 5). Each step ends with evidence, not a claim.

## Review (asked to review a diff or PR, not to change it)

Don't edit code. Write the review in the output format the request specifies, exactly.

### A. Find the defect

1. Read the whole diff, then the code around it: the callers, the callees, the file's other uses of the same value, lock, resource or flag. A change is wrong because of how it meets the code it touches, so the changed lines alone are not enough.
2. For each hunk ask, in order: what input or state makes this wrong? What did the old code guarantee that the new code drops (a guard, a lock, a null or empty check, a cleanup, an ordering, a default, a backward-compatible path)? What happens on the error path, the retry, the concurrent call, the empty or huge input, the second environment?
3. Trace each suspicious case with concrete values until you can say "when X, then Y happens instead of Z". If X is plausible but you can't confirm it from the code you have (a subclass, a caller, a config), it is still a finding: state X as the condition, and rate it by what Y costs. Don't drop a deadlock, data-loss, security or compatibility risk only because you didn't prove X.
4. Rank by impact: data loss or corruption, security, wrong results, crashes and hangs, resource leaks, concurrency, then API or behaviour compatibility. Style, naming and docs come last or not at all.

### B. Write each finding

1. **Anchor on the line to edit**: the declaration, value, condition or call you would change to fix it, not the line where the symptom shows. If several lines are wrong the same way, give each its own finding (within the limit below).
2. **One cause per finding**, stated as: what breaks, in which situation, and the effect. Say what the old code did, if that is the point. Never bundle two defects in one line.
3. **Severity** (be honest, a senior reviewer is believed because the ratings hold):
   - `blocker` or `major`: deadlock or hang; data loss or corruption; a security hole; a connection, file or lock left open on an error path; wrong results on a normal input; a change that breaks existing users, callers or environments.
   - `minor`: a real defect with a narrow trigger or a small effect.
   - `nit`: style or taste. Leave nits out unless the request asks for them.
4. **At most 5 findings in total**, most severe first. When there are more, keep the 5 most severe. Lead with the most serious defect you found, even if it is a risk with a stated condition, and put narrow or minor items after it. Don't pad with style items, "consider" items or praise.
5. Re-read the list once: each finding needs a stated "when X, then Y" and a severity that matches Y; check each line number against the `after/` file.

## Change

### 1. Scope, before any edit

1. Restate the ask in one line, including what the user needs, not only the ticket's literal words.
2. Find every place the behaviour lives. Grep for the function, query, table, config key or resource. List all call sites and sibling paths: other endpoints, jobs, bulk or admin paths, other environments, the second copy of the same logic.
3. Read the existing tests and find out how they run.
4. Write down the assumptions you make where the ticket is silent.
5. Load the matching role module before editing, and more than one if the change spans them:
   - `seniorgate-backend`: services, APIs, database access, auth, background jobs.
   - `seniorgate-data-engineer`: ETL/ELT, SQL models, batch or stream jobs, data quality.
   - `seniorgate-devops`: Dockerfiles, Kubernetes, Terraform, CI/CD, monitoring and alerts.

### 2. Reproduce with a failing test, before the fix

1. Add a test, in the repository's existing test files and style, that exercises the reported bug or the new behaviour.
2. Run it now, against the unchanged code, and see it **fail**. If it passes, it doesn't catch the bug. Change it until it fails.
3. Cover the edge the ticket implies but doesn't spell out: the second call site, empty input, a rerun or retry, a boundary value, bad input.
4. Never delete, skip or weaken an existing test to get a green suite.

### 3. Fix the cause

1. Fix the root cause at every call site from step 1, not only the one the ticket names.
2. Keep existing interfaces compatible unless the ticket says otherwise: response shapes, function signatures, file formats, CLI flags, config keys.
3. Make the safe path the default: timeouts and caps on anything unbounded, writes that are safe to retry, and loud failure on bad input instead of silently skipping it.
4. Schema or data changes: never edit a migration that may already have run. Add a new one. Destructive changes go expand → backfill/migrate → contract. Name the contract step as a follow-up.
5. No secrets in code, config, images or logs. Read them from the environment or a secret store.
6. Change only what the task needs. No drive-by refactors.

### 4. Verify

1. Run the full test suite. Everything passes, including the new test.
2. If you didn't watch the new test fail in step 2, prove it now: temporarily undo the fix, run the test, see it fail, restore the fix.
<!-- gate -->
3. Optional gate, only if the repository opted in (a `.seniorgate/gates` file or `SENIORGATE_GATES=1`): `python "<this skill's directory>/checks/sg_check.py"` from the repository root. It checks only the files you changed, takes about two minutes at most, and blocks you at most once. Fix every `FAIL`; fix or justify each `WARN`. Without the opt-in, skip this step.
<!-- /gate -->
4. Read your own diff once: no debug output, no unrelated edits, no TODOs standing in for the fix.

### 5. Final message

End with these lines:

- **Changed:** each file and why, one line each.
- **Evidence:** the test you added, and the commands showing it fails on the old code and passes now.
- **Risks:** what could still break, who or what data is affected, and what someone must do next. For example: rotate a secret that was exposed, run the contract migration after the deploy, watch a metric.
- **Rollback:** how to undo the change safely (revert, down migration, flag off), and anything that can't be undone.

State limits plainly. "Not tested against production data" beats an unverified claim.
