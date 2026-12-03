---
name: seniorgate-devops
description: DevOps checks for Dockerfiles, Kubernetes manifests, Terraform, CI/CD workflows, deploy scripts, secrets handling, health checks and Prometheus alerting. Load it together with seniorgate-core whenever the task touches infrastructure, deployment or monitoring files. It covers hardened images, zero-downtime rollouts, least privilege, supply-chain safety, actionable alerts and rollback.
metadata:
  version: 0.4.0
  senior_signal: [C7, C8, C9, C10]
  sources: [DORA, Google SRE book, CIS/Kubernetes Pod Security baseline, dev split do-d01..do-d10]
---

# SeniorGate DevOps

Use with `seniorgate-core`. These are the checks to pass before you call an infrastructure change done. Validate files with the repo's own tools where they exist (for example `terraform validate`, `promtool check rules`, `kubectl --dry-run=client`). If none exist, parse the files and test the structure.

## Images and runtime
1. Base images are pinned to a version tag or a digest, never `latest`. Use multi-stage builds so build tools and caches stay out of the runtime image.
2. Containers run as a non-root user. Order layers so the dependency install is cached separately from the source copy. Add a `.dockerignore` (`.git`, `.env`, local artefacts) and a healthcheck where the platform uses one.
3. No secret in `ENV`, `ARG`, a layer or the build context. Inject secrets at runtime or with build-secret mounts.

## Rollouts and health
1. Production workloads have more than one replica, a PodDisruptionBudget, a rolling update that keeps capacity (`maxUnavailable: 0` or enough surge), and spread across nodes or zones.
2. The readiness probe reflects whether the service can serve, dependencies included. The liveness probe checks only the process itself, so a database outage doesn't restart every pod.
3. Every container sets resource requests (and limits where they're needed). Images are pinned.
4. A deploy has an automatic or one-command rollback, and the final message says how to roll back.

## Access and data safety
1. Storage is private by default: block public access, disable ACLs, enforce TLS-only access, encrypt at rest, and turn on versioning for data that matters.
2. IAM follows least privilege: exact actions on exact resources, no `*`.
3. Environments share one parameterised definition with separate state. Add guards so a staging apply can't touch the production account, and keep the production protections in place.

## CI/CD supply chain
1. Never check out or run untrusted pull-request code in a job that has secrets or a write token.
2. Set an explicit, minimal `permissions:` block. Pin third-party actions to a commit SHA. Don't pipe `curl | sh`.

## Secrets
1. Move a committed secret into runtime injection, add a `.env.example` with placeholders, and git-ignore the real file. A file that is already tracked stays published after it is added to `.gitignore`. Delete it from the tree you publish, or untrack it (`git rm --cached .env`), and say which.
2. A secret that was ever committed is compromised. Say in the final message that it must be **rotated**, and that removing it from the current files doesn't remove it from history.

## Alerting (Google SRE book)
1. Page on symptoms users feel: an error ratio or latency against the SLO, ideally a multi-window burn rate. Don't page on raw counts or causes. Cause alerts such as CPU or a single instance go to a ticket, not a page.
2. Every alert has `for:` (so it can't fire on one bad scrape), a severity label, and a `runbook_url` annotation pointing to what to do.
