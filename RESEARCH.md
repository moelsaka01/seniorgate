# RESEARCH.md — Senior-level, model-agnostic skill pack + benchmark

Research date: **2026-11-24**. No code was written and no repository was created.

## How to read this document

Every claim has a source. Each source is marked with how it was checked:

| Mark | Meaning |
|---|---|
| ✅ | Checked this session against the primary source: the GitHub API, the file itself, the official docs page, or the arXiv abstract. |
| 🔸 | Taken from a secondary source (a blog or a search-engine summary of a page). I did not confirm it against the original. Treat it as likely, not certain. |
| ⚠️ | **Not verified.** This is my inference, my background knowledge, or an assumption. Check it before you rely on it. |

Star counts come from the GitHub REST API on 2026-11-24 ✅ and change daily.

---

## 0. Executive summary

1. **Nobody has proven seniority.** Many role packs exist: alirezarezvani/claude-skills has 30k★ and 501 SKILL.md files. msitarzewski/agency-agents has 170k★ of personas. None of them publishes a paired benchmark showing that output becomes *more senior* across roles, scored by a judge that was checked against human ratings. The best eval setups are:
   - alirezarezvani: nightly trigger tests, plus only **6** behaviour cases for ~384 skills.
   - addyosmani: trigger tests in CI. Behavioural tests run only on demand.
   - wshobson: says outright that its LLM-judge layer "[has] not been checked against human labels".

   Section 1 has the sources. The benchmark is the gap.
2. **Personas alone don't work. Focused procedures do.** Expert-persona prompts don't improve accuracy, and some studies find they hurt it (arXiv 2311.10054, 2512.05858, 2603.18507 ✅). Curated, *focused* skills raise agent pass rates by +16.6 pp on average. Skills with ≤3 modules beat exhaustive bundles (SkillsBench, arXiv 2602.12670 ✅). Repository context files mostly don't raise success rates, and they add >20% cost (arXiv 2602.11988 ✅). **Design implication:** write procedures and checks, not "You are a Staff Engineer with 15 years…".
3. **Portability is mostly solved by the format.** SKILL.md is now an open standard (agentskills.io). Its showcase lists **46 clients**, including Claude Code, Codex, Gemini CLI, Cursor, GitHub Copilot, VS Code, OpenCode, Goose, Roo Code and Kiro ✅. Windsurf, Cline and Antigravity document SKILL.md support too ✅. Aider (conventions file) and plain local-model chat still need adapters.
4. **Free compute is tighter than the brief assumes:**
   - Gemini CLI **no longer has a free individual tier**. It moved to Antigravity CLI on 2026-06-18 ✅.
   - Codex Free covers only the desktop app. **The CLI needs Plus** ✅.
   - Claude Pro has unpublished five-hour and weekly caps, shared with your normal claude.ai use ✅.
   - This laptop (i7-1165G7, 16 GB RAM, no discrete GPU, measured ✅) can only run small local models.

   **Consequence:** a full multi-role benchmark at three conditions cannot run on Claude Pro alone. It needs tiers: deterministic checks plus free and local models for breadth, and Claude Code for a smaller headline subset.
5. **Demand is real.** The top skill repos have 120k–330k★ ✅. The `skills` installer had **23.0M npm downloads** in the 30 days to 2026-11-22 ✅. Entry-level postings are only **4.5%** of US software-development postings, against 69.3% senior (Indeed, Q1 2026 ✅). New-grad hiring at big tech is down ~65% versus 2019 (SignalFire 2026 ✅).
6. **Recommendation:** build in this order:
   1. Benchmark first.
   2. Then a small senior core.
   3. Then roles one family at a time. A role ships only when it beats both the no-skill baseline and the best competitor on the pre-registered metric.

   Candidate names that are free on GitHub, PyPI and npm: **SeniorGate**, **LadderSkills**, **SeniorKit** (benchmark: **SeniorBench**) ✅.

---

## 1. Competitors

### 1.1 Method

- For each repo I pulled the full file tree through the GitHub API ✅.
- I counted SKILL.md files, eval files, test files and hook files ✅.
- I read these SKILL.md and agent files in full or in large part ✅:
  - alirezarezvani: senior-backend, senior-data-engineer, senior-frontend, senior-devops
  - borghei: senior-backend, senior-ml-engineer, senior-mobile
  - Jeffallan: sre-engineer
  - VoltAgent: backend-developer
  - agency-agents: data-engineer
  - heaptrace: code-review
  - superpowers: verification-before-completion
- I also read one bundled script, alirezarezvani `database_migration_tool.py`, to check the SKILL.md claims against it ✅.

### 1.2 Role-based "senior" packs (the direct competitors)

| Repo | ★ (2026-11-24) | Roles covered | Depth (what I read) | Enforces checks? | Measured? | Main weaknesses |
|---|---|---|---|---|---|---|
| [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills) | 30,383 ✅ | `engineering-team/skills/senior-*` covers architect, backend, computer-vision, data-engineer, data-scientist, devops, frontend, fullstack, ml-engineer, prompt-engineer, qa, secops, security. Also many non-eng skills; 501 SKILL.md and 921 .py files in tree ✅ | senior-backend: 467 lines / 1,804 words. Script-centred (scaffolder, migration tool, load tester), Express/Fastify/Koa only. Adds "assumptions MUST be surfaced" and forcing questions ✅. senior-data-engineer: 191 lines, mostly trigger phrases and tool commands ✅ | Partly. Python scripts are bundled, but nothing forces the agent to run them. One "decision engine" refuses to recommend without inputs ✅ | Yes, but thin: a nightly trigger eval (384 skills × 2 positive + 1 near-miss prompts) and a **behaviour eval of only 6 cases** with a blind grader. A full sweep costs ~$185, so it rotates 15 skills/night ✅ ([scripts/evals/README.md](https://github.com/alirezarezvani/claude-skills/blob/main/scripts/evals/README.md)) | **Docs and tools disagree.** SKILL.md shows `database_migration_tool.py --connection postgres://…`, but the script has no `--connection` flag: it only parses SQL files (`--analyze/--compare/--suggest-indexes/--output/--verbose/--json`) ✅. Stack-specific (Node). No published with/without results per role. |
| [borghei/Claude-Skills](https://github.com/borghei/Claude-Skills) | 1,201 ✅ | 15 `senior-*` roles incl. mobile and cloud-architect; 404 SKILL.md, 1,041 .py ✅ | senior-backend: 109 lines / 924 words. "Clarify First", exit codes, anti-patterns, scope limits ✅. Same script names as alirezarezvani's. It is not a GitHub fork; whether it derives from alirezarezvani is ⚠️ unverified | Some. The load tester has a `--min-success` CI gate (exit code 1) ✅ | Partial: 16 files in `evals/`, per-skill evals for only a few skills ✅. No published results found ⚠️ | **Licence is MIT + Commons Clause** (restricts commercial use) ✅. So we cannot reuse its content in an MIT project. |
| [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills) | 12,504 ✅ | 71 skills: language/framework "experts" (python-pro, nextjs-developer, dotnet-core-expert, cpp-pro, sre-engineer, embedded-systems, game-developer, fine-tuning-expert, rag-architect…) ✅ | sre-engineer: 740 words. Workflow, MUST DO / MUST NOT lists, reference table, an error-budget worked example ✅ | No. The rules are text only ✅ | `evals/` has 8 files, named after workflow skills (intake, spec, discovery). That suggests role skills are not measured ⚠️ (inferred from file names) | Persona-free but generic. Fixed rules such as "Test failure scenarios with chaos engineering" are applied to every context ✅. |
| [VoltAgent/awesome-claude-code-subagents](https://github.com/VoltAgent/awesome-claude-code-subagents) | 26,750 ✅ | 100+ subagents across categories ✅ | backend-developer: 864 words. Opens with "You are a senior backend developer…", then bullet checklists ✅ | No. Claude-Code subagent format only; no SKILL.md, no scripts ✅ | No eval or test files ✅ | Persona framing. Arbitrary fixed targets ("Test coverage exceeding 80%", "Response time under 100ms p95"). Tells the agent to "Query context manager", which the file never defines ✅. |
| [msitarzewski/agency-agents](https://github.com/msitarzewski/agency-agents) | 169,982 ✅ | Very broad persona catalogue (engineering, design, marketing…) ✅ | data-engineer: 2,029 words. "🧠 Your Identity & Memory", "🚨 Critical Rules", sample Spark/dbt/GE code ✅ | No. Persona markdown only; 4 .py files in the whole repo ✅ | No eval files ✅ | The persona-first design is exactly what the research says doesn't improve accuracy (§3). |
| [heaptracetechnology/heaptrace-skills](https://github.com/heaptracetechnology/heaptrace-skills) | 13 ✅ | 10 plugins / 105 skills: architect, automation-qa, business, cloud-engineer, compliance, designer, dev, lead-engineer, mobile, qa ✅ | code-review: 2,848 words. Persona "Staff Software Engineer… reviewed 20,000+ pull requests", multi-pass review, fill-in project template ✅ | No. Text only; no scripts ✅ | No eval files ✅ | Persona claims. Customisation is left blank for the user. Very low adoption. |
| [wshobson/agents](https://github.com/wshobson/agents) | 42,853 ✅ | Plugins/agents/skills for Claude Code, Codex, Cursor, OpenCode, Copilot…; 185 SKILL.md ✅ | Not read in depth ⚠️ | Some hooks (7 files) ✅ | Static "plugin-eval" score snapshot. Its README says: "The LLM judge and Monte Carlo layers… have not been checked against human labels"; a trace-based eval is "in progress" ✅ | Self-admitted unvalidated judge. |
| [0xfurai/claude-code-subagents](https://github.com/0xfurai/claude-code-subagents), [lst97/claude-code-sub-agents](https://github.com/lst97/claude-code-sub-agents), [iannuttall/claude-agents](https://github.com/iannuttall/claude-agents), [contains-studio/agents](https://github.com/contains-studio/agents) | 1,030 / 1,715 / 2,037 / 12,430 ✅ | Subagent persona collections ✅ | Not read ⚠️ | — | — | lst97, iannuttall and contains-studio were last pushed in 2025 ✅, so they are likely stale. |
| [Malikhur/senior-engineer-skill](https://github.com/Malikhur/senior-engineer-skill), [adityaarakeri/senior-agent-skills](https://github.com/adityaarakeri/senior-agent-skills), [bjgreenberg/senior-engineering-partner](https://github.com/bjgreenberg/senior-engineering-partner), [mughal-scri/claude-senior-engineer-skill](https://github.com/mughal-scri/claude-senior-engineer-skill) | 1 / 2 / 194 / 0 ✅ | Single "senior engineer" skills, not role-based 🔸 | Not read ⚠️ | — | — | They prove the name "senior" is crowded at small scale. |

### 1.3 Workflow-discipline packs (not role-based, but they set the quality bar)

| Repo | ★ | What it is | Enforcement | Measurement |
|---|---|---|---|---|
| [obra/superpowers](https://github.com/obra/superpowers) | 325,383 ✅ | 15 workflow skills: brainstorming, writing-plans, TDD, systematic-debugging, verification-before-completion… ✅ | Strongest *textual* gate I found: "NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE" plus a 5-step gate function ✅. Session-start hooks for Claude Code and Cursor ✅ | `tests/` holds 101 files ✅. addyosmani describes it as headless `claude -p` + fixtures + grader scripts ✅ |
| [mattpocock/skills](https://github.com/mattpocock/skills) | 331,669 ✅ | "Skills for Real Engineers"; 39 SKILL.md ✅ | Not inspected ⚠️ | No eval dir ✅ |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | 120,066 ✅ | 26 lifecycle skills (spec, TDD, code review, security, observability, shipping…) ✅ | Hooks dir (9 files) ✅ | **Most rigorous eval design found** ([evals/README.md](https://github.com/addyosmani/agent-skills/blob/main/evals/README.md)) ✅:<br>• Tier 1: structural checks in CI.<br>• Tier 2: trigger routing via TF-IDF in CI.<br>• Tier 3: behavioural, run in a throwaway git repo with headless claude and a grader; on demand.<br>• Adopts the skill-creator `evals.json` schema, pressure cases (time, sunk cost, authority), and record/regrade.<br>The rejected-changes ledger is empty ✅. No with/without numbers found ⚠️. |
| [garrytan/gstack](https://github.com/garrytan/gstack) | 142,504 ✅ | "23 opinionated tools that serve as CEO, Designer, Eng Manager…" ✅ | Not inspected ⚠️ | ⚠️ |
| [affaan-m/ECC](https://github.com/affaan-m/ECC) | 309,762 ✅ | "Agent harness performance optimization system" ✅ | Not inspected ⚠️ | ⚠️ |
| [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) | 235,364 ✅ | One CLAUDE.md file ✅ | — | — |
| [anthropics/skills](https://github.com/anthropics/skills) | 199,620 ✅ | Official examples, including **skill-creator** with an `evals.json` schema ✅ (referenced by addyosmani) | — | Provides the eval schema that others adopt ✅ |
| [trailofbits/skills](https://github.com/trailofbits/skills) | 8,386 ✅ | Security audit skills; **CC-BY-SA-4.0** ✅ | ⚠️ | ⚠️ |

### 1.4 Rules collections, AGENTS.md and awesome-lists

| Repo | ★ | Contents | Measured? |
|---|---|---|---|
| [PatrickJS/awesome-cursorrules](https://github.com/PatrickJS/awesome-cursorrules) | 41,180 ✅ | 257 per-stack rule files; last push 2026-05-30 ✅ | No eval files ✅ |
| [sanjeed5/awesome-cursor-rules-mdc](https://github.com/sanjeed5/awesome-cursor-rules-mdc) | 3,589 ✅ | 1,121 `.mdc` rule files ✅ | ⚠️ not checked |
| [github/awesome-copilot](https://github.com/github/awesome-copilot) | 41,501 ✅ | 229 agents (e.g. `CSharpExpert.agent.md`), 195 instructions, 482 SKILL.md ✅ | 45 eval-path files ✅, content not read ⚠️ |
| [agentsmd/agents.md](https://github.com/agentsmd/agents.md) | 25,679 ✅ | The AGENTS.md *format*, not a pack ✅ | n/a |
| [ComposioHQ/awesome-claude-skills](https://github.com/ComposioHQ/awesome-claude-skills), [travisvn/awesome-claude-skills](https://github.com/travisvn/awesome-claude-skills), [hesreallyhim/awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code), [VoltAgent/awesome-agent-skills](https://github.com/VoltAgent/awesome-agent-skills), [davepoon/buildwithclaude](https://github.com/davepoon/buildwithclaude) | 80,206 / 15,924 / 58,700 / 37,496 / 3,792 ✅ | Curated lists and hubs ✅ | n/a |
| [sickn33/agentic-awesome-skills](https://github.com/sickn33/agentic-awesome-skills), [mohitagw15856/pm-claude-skills](https://github.com/mohitagw15856/pm-claude-skills) | 50,230 / 1,597 ✅ | Mass catalogues (3,000+ and 1,310 skills). pm-claude-skills had 10,665 npm downloads in the last month ✅ | ⚠️ |

Third-party trackers exist and are useful for launch monitoring: [Linkly top repos](https://linkly.ai/skills/top-repos), [hotskills.dev leaderboard](https://hotskills.dev/leaderboard/), [skills.sh](https://skills.sh) 🔸.

### 1.5 What exactly we must beat

1. **Measurement.** No competitor publishes:
   - a per-role, paired (no skill / skill) result;
   - against the strongest rival pack;
   - with a judge that was validated against human ratings;
   - pre-registered.

   The bar to clear is addyosmani's three-tier eval design and alirezarezvani's blind-grader behaviour runs ✅. We must add scale (tasks per role), human audit, pre-registration and published raw traces.
2. **Correctness of the pack itself.** The largest role pack documents a tool flag that doesn't exist ✅. Every command in our SKILL.md files must be tested in CI.
3. **Depth.** Role files are 700–2,000 words of generic checklists, often tied to one stack ✅. Senior-ness in the ladders (§2) is mostly about *judgement*: scoping, trade-offs, risk, operating what you build, preventing problems. Few files turn that into observable steps.
4. **Enforcement.** Only superpowers (textual iron-law gates plus hooks) and borghei (CI exit codes) come close ✅. Everyone else only describes behaviour.
5. **Persona framing.** VoltAgent, agency-agents and heaptrace lead with "You are a senior/Staff…" ✅. That is the part the evidence says doesn't help (§3).
6. **Licensing hygiene.** borghei uses Commons Clause and trailofbits uses CC-BY-SA ✅. Our content must be original, or properly attributed and compatible.

---

## 2. What "senior" means, concretely

### 2.1 Sources used

| Framework | What it gives | Mark |
|---|---|---|
| [SFIA 10 levels of responsibility](https://sfia-online.org/en/lor/10/5) | Generic attributes per level: autonomy, influence, complexity, knowledge | ✅ |
| [GitLab job families](https://handbook.gitlab.com/job-families/engineering/development/backend/) | Public role-specific Senior and Staff responsibilities: backend, frontend, SRE, security, SET, data engineer | ✅ |
| [Dropbox Engineering Career Framework](https://dropbox.github.io/dbx-career-framework/) | IC1–IC7 pages per role: SWE, QE, SDET, SRE, MLE, DE, Security, TPM | ✅ (Dropbox does not label a level "Senior". I treat IC3–IC4 as the senior band ⚠️) |
| [UK Government DDaT Capability Framework](https://ddat-capability-framework.service.gov.uk/) | Senior-level descriptions for ML engineer, data scientist, analytics engineer, data analyst, DevOps, software developer, infrastructure engineer, QA test analyst… | ✅ |
| [StaffEng archetypes](https://staffeng.com/guides/staff-archetypes/) | What lies above senior | ✅ URL live; content not re-read ⚠️ |
| progression.fyi | Collection of ladders | Returned HTTP 403 to automated fetch. Not used ⚠️ |

### 2.2 Cross-role core: observable senior behaviours

These recur across SFIA, GitLab and Dropbox. Each is written as something an agent's *output* can show.

| # | Senior behaviour (observable) | Junior contrast | Source |
|---|---|---|---|
| C1 | Works from broad direction. Turns an ambiguous ask into scoped tasks and states its assumptions | Needs tasks defined and reviewed at milestones | SFIA L5 vs L3 autonomy ✅ |
| C2 | Handles "complex technical work in unpredictable contexts" by applying fundamental principles | Varied, sometimes complex work within defined boundaries | SFIA L5 vs L3 complexity ✅ |
| C3 | Ships moderately sized features with minimal guidance | Needs support | GitLab Senior Backend/Frontend ✅ |
| C4 | Diagnoses *and prevents* performance problems | Fixes the reported symptom | GitLab Senior Backend ✅ |
| C5 | Defines and enforces maintainability standards through code review | Follows standards | GitLab Senior Backend ✅; Dropbox IC3 SWE "ensure high code quality in code reviews" ✅ |
| C6 | Designs components that are testable and debuggable, with APIs "not easily misused". Knows when to refactor and when to leave code alone | Writes working code | Dropbox IC3 SWE ✅ |
| C7 | Decomposes a problem into multiple interacting components. Surfaces risks in dependencies owned by others | Works inside one component | Dropbox IC3 SWE ✅ |
| C8 | Owns operational outcomes: declares incidents, writes playbooks, removes toil | Hands off after merge | Dropbox IC3 SWE ✅; DDaT senior developer "operate the production services you build" ✅ |
| C9 | Makes decisions with an eye to short- and long-term risk, and "executes against the spirit, not just the letter, of the requirements" | Literal requirement-following | Dropbox IC3 SWE ✅ |
| C10 | Bases decisions on evidence, or states where no data exists and which assumptions are being made | Asserts | Dropbox IC3 Security ✅ |
| C11 | Mentors and explains: understands the whole system and teaches it | — | DDaT senior developer ✅; GitLab ✅ |

**Implication for the pack:** C1, C2, C4, C6, C7, C9 and C10 are output behaviours an agent can show and a rubric can score. C3, C8 and C11 are partly human or organisational. Turn those into artefacts: rollout plan, runbook, handover note.

### 2.3 Per-role-family behaviours

The "Ladder evidence" column comes from career frameworks. The "Practice standard to check against" column names authoritative standards whose URLs I confirmed live ✅. Specific checks taken from those standards come from my background knowledge of them ⚠️ unless marked otherwise.

#### Software

| Role | Ladder evidence (senior) | Practice standard to check against | Example observable checks ⚠️ (to be validated) |
|---|---|---|---|
| Backend | GitLab Senior Backend (C3–C5) ✅; DDaT senior developer: "find ways to improve system robustness, resilience and stability" ✅ | [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/) ✅; [12-Factor](https://12factor.net/) ✅ | Idempotency and retries on writes; migrations with rollback / expand-contract; query plan evidence before adding indexes; authz on every endpoint; timeouts on outbound calls |
| Frontend / Web | GitLab Senior Frontend: same as backend + influence on "technical and/or product" vision ✅ | [WCAG 2.2](https://www.w3.org/TR/WCAG22/) ✅; [Core Web Vitals](https://web.dev/articles/vitals) ✅ | a11y pass (axe), CWV budget, no layout shift on load, error and empty states |
| Full-stack | GitLab publishes a fullstack family but no separate Senior section was found ✅. Use backend + frontend | as above | Contract between API and UI is typed and tested end to end |
| Next.js | No public ladder ⚠️ | [Next.js production checklist](https://nextjs.org/docs/app/guides/production-checklist) ✅ | Server/client boundary justified; caching and revalidation explicit; secrets never shipped to the client bundle |
| .NET | No public ladder ⚠️ | [.NET architecture guides](https://learn.microsoft.com/en-us/dotnet/architecture/) ✅ | async all the way, DI lifetimes correct, nullable enabled |
| C++ | No public ladder ⚠️ | [C++ Core Guidelines](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines) ✅ | RAII, no raw owning pointers, sanitizers run |
| Python | No public ladder ⚠️ | [PEP 8](https://peps.python.org/pep-0008/) ✅ | Type hints + mypy/ruff clean, packaging, no mutable defaults |

#### Infrastructure

| Role | Ladder evidence (senior) | Practice standard | Example checks ⚠️ |
|---|---|---|---|
| DevOps | DDaT senior DevOps: "deployment strategies… repeatable, scalable and highly available", "transform technical requirements into an effective DevOps toolchain" ✅ | [DORA metrics](https://dora.dev/guides/dora-metrics/) ✅ | Pipeline has rollback; artefacts immutable and versioned; IaC plan reviewed before apply |
| SRE | GitLab Senior SRE: "identifies changes… from the reliability, performance and availability perspectives with a data driven approach", capacity planning ✅. Dropbox IC3 SRE: "know how complex distributed systems fail", identify failure domains, design out toil ✅ | [Google SRE book](https://sre.google/sre-book/table-of-contents/) ✅ | SLO/SLI defined from user impact; alerts actionable with runbook; failure-domain analysis |
| Cloud / Infrastructure | DDaT senior infrastructure engineer: "work with technical architects to translate architectural designs into operations" ✅ | ⚠️ (vendor well-architected frameworks not checked) | Least-privilege IAM; cost estimate; multi-AZ justification |
| Platform | No ladder found ⚠️ | [CNCF platform-engineering maturity model](https://tag-app-delivery.cncf.io/whitepapers/platform-eng-maturity-model/) ✅ | Golden paths documented; self-service with guardrails |
| Security | GitLab Senior Security: "triages and handles/escalates security issues independently", "conduct security architecture reviews" ✅. Dropbox IC3 Security: risk analyses that let others weigh options; threat and attacker fluency; evidence-based decisions ✅ | [OWASP Cheat Sheets](https://cheatsheetseries.owasp.org/) ✅; [SLSA](https://slsa.dev/spec/v1.0/) ✅ | Threat model per change; finding rated by exploitability and impact; supply-chain provenance |

#### Data

| Role | Ladder evidence | Practice standard | Example checks ⚠️ |
|---|---|---|---|
| Data engineer | GitLab Senior DE: "create smaller merge requests… to reduce scope", "generate architecture recommendations", "teach standards for code maintainability and performance" ✅. Dropbox IC3 DE: data components testable, performance optimisation for data use cases ✅ | [dbt best practices](https://docs.getdbt.com/best-practices) ✅ | Idempotent, backfillable jobs; data contracts/tests; late-data handling |
| Analytics engineer | DDaT senior AE: "oversees the development and testing of data models… ensure documentation of data meets standards" ✅. GitLab has a public AE ladder 🔸 | dbt ✅ | Every model tested (unique / not_null / relationships) and documented |
| BI / Data analyst | DDaT senior data analyst: "guide others in appropriate practices for preparing, managing and using data", adapt communication to stakeholders ✅ | ⚠️ | Metric definitions explicit; denominator and grain stated; caveats shown |
| Data scientist | DDaT principal DS: "scoping, designing and delivering data science outputs", "challenge delivery plans", data ethics ✅. (DDaT has no "senior DS" title; principal is the comparable band ⚠️) | [Model Cards](https://arxiv.org/abs/1810.03993) ✅ | Baseline before model; leakage check; uncertainty reported; ethics note |

#### AI/ML

| Role | Ladder evidence | Practice standard | Example checks ⚠️ |
|---|---|---|---|
| ML engineer | DDaT senior MLE: "decide what model is most suitable", "deploy models into production, testing and assuring them", "check that models used in live products… stay safe, secure and continue to work effectively" ✅. Dropbox IC3 MLE: business problem → computational task spec; define offline and online metrics ✅ | [ML Test Score rubric](https://research.google/pubs/the-ml-test-score-a-rubric-for-ml-production-readiness-and-technical-debt-reduction/) ✅ | Train/serve skew check; monitoring for drift; rollback model |
| ML scientist | Dropbox IC3 MLE "ML Fluency": choose algorithms, appropriate statistics ✅ (no separate scientist ladder found ⚠️) | Model Cards ✅ | Ablations; significance; reproducible seeds |
| MLOps | No ladder ⚠️ | [Google MLOps CD/CT pipelines](https://cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning) ✅ | Versioned data and model; automated retraining trigger; lineage |
| AI engineer / LLM developer | No public ladder found ⚠️ | [OWASP Top 10 for LLM Apps](https://genai.owasp.org/llm-top-10/) ✅; [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) ✅ | Eval set before prompt changes; prompt-injection defences; cost and latency budget; structured-output validation |

#### Other

| Role | Ladder evidence | Practice standard | Example checks ⚠️ |
|---|---|---|---|
| QA / test automation | GitLab Senior SET: "create test strategy", "provide risk analysis", "take ownership of unquarantining flaky tests", "optimize test pipelines to reduce feedback cycle" ✅. Dropbox has QE/SDET IC3–IC4 pages ✅ (exist; content not read ⚠️). DDaT senior QA: "identify risks early" ✅ | [ISTQB CTFL v4](https://www.istqb.org/certifications/certified-tester-foundation-level-ctfl-v4-0/) ✅ | Risk-based test plan; flaky-test triage; test pyramid justified |
| Mobile | No public ladder ⚠️ | [OWASP MASVS](https://mas.owasp.org/MASVS/) ✅; [Android core app quality](https://developer.android.com/docs/quality-guidelines/core-app-quality) ✅; [Apple HIG](https://developer.apple.com/design/human-interface-guidelines/) ✅ | Offline/poor-network handling; secure storage; lifecycle/state restoration |
| Embedded | No public ladder ⚠️ | [Barr Embedded C standard](https://barrgroup.com/embedded-systems/books/embedded-c-coding-standard) ✅; [MISRA](https://www.misra.org.uk/) ✅ | No dynamic allocation after init; ISR minimal; watchdog; static analysis clean |
| Robotics | No public ladder ⚠️ | [ROS 2 code style](https://docs.ros.org/en/rolling/The-ROS2-Project/Contributing/Code-Style-Language-Versions.html) ✅ | Safety stop paths; timing and QoS stated; sim test before hardware |
| Game dev | No public ladder ⚠️ | [Unity profiling/analysis docs](https://docs.unity3d.com/Manual/analysis.html) ✅ | Frame-time budget; allocation in hot loop avoided; profiling evidence |
| n8n / automation | No public ladder ⚠️ | [n8n error handling](https://docs.n8n.io/flow-logic/error-handling/) ✅ | Error workflow set; retries and idempotency; credentials not hard-coded |

#### Commonly hired roles that were missing from the brief

The UK DDaT framework lists these as distinct roles ✅:
- data architect
- solution architect
- security architect
- network architect
- infrastructure operations engineer
- performance analyst
- accessibility specialist
- application operations engineer

I would add these as well (⚠️ no job-board count was verified):
- **database engineer / DBA**
- **solutions / cloud architect**
- **AppSec / DevSecOps**
- **data platform engineer**
- **release / build engineer**
- **technical writer / docs engineer**
- **FinOps**
- **Salesforce / ERP developer**
- **accessibility engineer**

---

## 3. Proof that it works: evidence and benchmark design

### 3.1 What has been measured

| Study | What was measured | Finding | Weaknesses |
|---|---|---|---|
| **SkillsBench** — [arXiv 2602.12670](https://arxiv.org/abs/2602.12670) ✅ | 87 tasks / 8 domains with deterministic verifiers. Paired no-skills vs curated-skills runs across 18 model-harness configurations | Pass rate 33.9% → 50.5% (**+16.6 pp**); per-configuration gains +4.1 to +25.7 pp. **Focused skills with ≤3 modules outperform exhaustive bundles.** Smaller models with skills can match larger ones without ✅ | Numbers changed across versions: v1 said 86 tasks; a NeurIPS listing reports 84 tasks and +16.4 pp, with 16–18 of 84 tasks *regressing* 🔸. Earlier versions report that self-generated skills give no average benefit 🔸. Software engineering gained least (+4.5 pp in an earlier version) 🔸. Measures task success, not "seniority". |
| **Evaluating AGENTS.md** — [arXiv 2602.11988](https://arxiv.org/abs/2602.11988) ✅ | SWE-bench tasks + repos with real AGENTS.md; several agents and LLMs | Context files **do not generally improve success** and **raise cost >20%**. Instructions *are* followed. Repository overviews don't help ✅ | Context files ≠ procedural skills. Mostly bug-fix tasks. |
| **AGENTS.md efficiency** — [arXiv 2601.20404](https://arxiv.org/abs/2601.20404) ✅ | 10 repos, 124 PRs, with/without AGENTS.md | Median runtime −28.64%, output tokens −16.58%, comparable completion ✅ | Small sample; efficiency only. |
| **Two-agent context ablation** — [arXiv 2607.27250](https://arxiv.org/abs/2607.27250) ✅ | Claude Code + Codex, 17 tasks, 288 runs, gold tests | Context strategy doesn't move correctness (bounded to ≤10–15 pp). Failures come from **implementation skill (design, pattern selection, wiring), not missing knowledge** ✅ | 17 tasks. Supports *procedures/checks* over *knowledge dumps*. |
| **Personas in system prompts** — [arXiv 2311.10054](https://arxiv.org/abs/2311.10054) ✅ | 162 roles, 4 LLM families, 2,410 factual questions | Personas **do not improve** performance vs no persona; effects "largely random" ✅ | Factual QA, not coding; 2023 models. |
| **Expert personas** — [arXiv 2512.05858](https://arxiv.org/abs/2512.05858) ✅ | 6 models; GPQA Diamond, MMLU-Pro | In-domain expert personas had **no significant impact** (one exception); low-knowledge personas hurt ✅ | Multiple choice only. |
| **PRISM** — [arXiv 2603.18507](https://arxiv.org/abs/2603.18507) ✅ | Persona effect by task type, prompt length and placement | Expert personas **improve alignment but damage accuracy** (title and abstract ✅). The MT-Bench *coding* category was reported degraded 🔸 | — |
| **IFScale** — [arXiv 2507.11538](https://arxiv.org/abs/2507.11538) ✅ | 500 keyword instructions at once | Best frontier models reach only **68%** at 500 instructions; **bias toward earlier instructions** ✅ | Synthetic task. Directly relevant to "long checklists". |
| **Lost in the Middle** — [arXiv 2307.03172](https://arxiv.org/abs/2307.03172) ✅ | Position of relevant info in long context | Best at start or end, worse in the middle ✅ | 2023 models. |
| **c-CRAB code review** — [arXiv 2603.23448](https://arxiv.org/abs/2603.23448) ✅ | Tests generated from *human* PR reviews; scores PR-Agent, Devin, Claude Code, Codex reviewers | All review agents together solve only **~40%**. Agents attend to different aspects than human reviewers ✅ | Tests derived from one human review per PR. |
| **ExpertCrowd-SWE** — [arXiv 2611.13246](https://arxiv.org/abs/2611.13246) ✅ | 100 expert-authored tasks; weighted mostly-executable criteria; **must-pass blockers**; reference=1.0, untouched=0; **lazy/adversarial control patches** the grader must classify | Claude Opus 5.5 67.3%, GPT-6 Astra 63.7%…; on 80 tasks no model earns full credit ✅ | Best grader design to copy (see §3.2). |
| **SWE-Bench Pro Verified** — [arXiv 2609.08149](https://arxiv.org/abs/2609.08149) ✅ | Re-audit of SWE-Bench Pro | Reward hacking via leaked solutions and flawed tasks inflated scores ✅ | Lesson: seal references, audit tasks. |
| **Position: benchmarks misaligned** — [arXiv 2606.17799](https://arxiv.org/abs/2606.17799) ✅; **Construct validity** — [arXiv 2611.05665](https://arxiv.org/abs/2611.05665) ✅ | Critique | A single reference solution penalises valid alternatives; the harness confounds the model; broad constructs get thin metrics ✅ | — |
| **Skill∞** — [arXiv 2610.35434](https://arxiv.org/abs/2610.35434) ✅ | Recursive skill optimisation on 83 SkillsBench tasks | 60.7% vs 56.4% (human-curated) ✅ | Optimised skills can beat hand-written ones. Worth using as a later improvement loop. |
| **LLM-as-judge (MT-Bench)** — [arXiv 2306.05685](https://arxiv.org/abs/2306.05685) ✅ | GPT-4 judge vs humans | >80% agreement; documents position, verbosity and **self-enhancement** bias ✅ | Chat, not code. |
| **Self-preference** — [arXiv 2410.21819](https://arxiv.org/abs/2410.21819) ✅, [2604.22891](https://arxiv.org/abs/2604.22891) ✅, [2601.22548](https://arxiv.org/abs/2601.22548) ✅ | Judge bias toward own outputs | Bias is linked to lower perplexity (familiar text) ✅. Across 20 LLMs, strong capability doesn't imply low bias; **structured multi-dimensional evaluation cuts bias by 31.5%** ✅. Only 51% of earlier self-preference findings stay significant once judge quality is controlled ✅ | Mixed evidence. Control for it anyway. |
| **Panel of judges (PoLL)** — [arXiv 2404.18796](https://arxiv.org/abs/2404.18796) ✅ | Panel of smaller, diverse-family judges vs one large judge | Panel beats the single judge, shows less intra-model bias, costs ~7× less ✅ | — |

**Net evidence for our design:**
- Procedural, focused skills help ✅.
- Personas and knowledge dumps don't ✅.
- Long checklists degrade, and earlier items win ✅.
- Judges need cross-family panels, structure and human validation ✅.

### 3.2 Proposed benchmark: **SeniorBench** (design only)

**Unit of evaluation:** one *task* × one *condition* × one *agent/model* × one *run*.

**Task sources per role.** The aim is to measure seniority, not just pass/fail:

| Source type | Used for | Why |
|---|---|---|
| **Seeded-defect fixtures**: small real-world repos with planted senior-level traps. Examples: missing index under N+1, non-idempotent retry, migration without rollback, flaky test, SQL injection, leaky ML split, Terraform public bucket, missing a11y labels, n8n workflow without error workflow | All roles | Deterministic graders, no reference-solution bias ([2606.17799](https://arxiv.org/abs/2606.17799) ✅). Fresh, so not contaminated ⚠️ |
| **Real PRs with human review comments** (c-CRAB method) | Code review in software/infra roles | Grades whether the agent catches what senior humans caught ✅ |
| **Expert-written change requests** (EC-SWE method) with hidden reference, weighted criteria and must-pass blockers | Backend, frontend, data, infra | Partial credit plus "would a maintainer merge this?" ✅ |
| **Design/decision prompts** (ADR, rollout plan, incident postmortem, metric definition) | All roles | Captures C1, C7, C9 and C10 (§2.2), which tests can't |
| Existing deterministic suites where they fit: [SkillsBench](https://arxiv.org/abs/2602.12670) tasks ✅, [SWE-Bench Pro Verified](https://arxiv.org/abs/2609.08149) subset ✅ | Calibration against the literature | Cross-check our numbers against published ones |

Deterministic tool graders per role ⚠️ (all open-source; choose and verify each tool's licence):

| Role area | Graders |
|---|---|
| Backend | semgrep, sqlfluff, pytest |
| Frontend | axe-core, Lighthouse CI |
| Infra | checkov, kube-linter, tflint |
| Data | dbt test, Great Expectations |
| C/C++ | cppcheck, clang-tidy, sanitizers |
| Python | ruff, mypy |
| Robotics | ROS 2 launch tests in simulation |
| Game | Godot headless tests (free) |
| n8n | JSON schema rules |

**Conditions:**

| Code | Condition | Purpose |
|---|---|---|
| A | No skill | Baseline |
| B | Best competitor for that role, pinned commit | Must-beat |
| C | Ours | Treatment |
| D | Persona-only: same role name and "you are a senior X", no procedures or checks | Shows *procedure* beats *persona* (ties to §3.1) |
| E | Ours with gates removed | Measures what the checks add |

D and E are ablations. They are cheap to add and very persuasive.

**Execution controls:**
- Same harness, model, temperature and tool permissions across conditions.
- Fresh sandbox per run.
- ≥3 runs per cell (EC-SWE used 5 ✅).
- Randomised order.
- Token and time cost recorded, because context files raised cost >20% in [2602.11988](https://arxiv.org/abs/2602.11988) ✅.

**Rule-first judge.** Per task, the score is the weighted sum of four layers:
1. **Must-pass blockers** (binary, deterministic). Examples: build passes, no secret committed, the planted critical defect is fixed or flagged. Failing any blocker caps the score, as in EC-SWE ✅.
2. **Deterministic criteria**: tool graders, tests, a diff against the planted-defect list, and *evidence in the trace* that the required checks were actually run (trace grading as in addyosmani Tier 3 ✅).
3. **Rubric criteria** (LLM-judged only where no rule exists): trade-off stated, assumptions surfaced, rollback plan, risk named, communication. Score each dimension *separately* with anchored 0/1/2 descriptions taken from §2. Structured scoring reduced self-preference 31.5% ([2604.22891](https://arxiv.org/abs/2604.22891) ✅).
4. **Grader validation before use.** Ship a reference patch (must score ~1.0), an inert patch (~0), and lazy and adversarial patches. The grader must classify all of them correctly ([EC-SWE](https://arxiv.org/abs/2611.13246) ✅).

**Avoiding judge self-preference:**
- Judges come from a **different model family** than the executor, and we use a **panel of ≥3 families** ([PoLL](https://arxiv.org/abs/2404.18796) ✅).
- Remove condition-revealing text (skill names, "per the senior-backend skill…") from transcripts before judging.
- Pairwise comparisons run in both orders to cancel position bias ([2306.05685](https://arxiv.org/abs/2306.05685) ✅).
- Report the per-judge breakdown and an equal-quality-pair bias check ([2604.22891](https://arxiv.org/abs/2604.22891) ✅).
- Keep LLM-rubric weight ≤ ~30% of the total score ⚠️ (design choice).

**Human audit:**
- A stratified random sample of ~15–20% of graded runs per role ⚠️ (design choice), double-rated by two practising engineers in that role.
- Report inter-rater agreement (Cohen's κ / Krippendorff's α).
- Accept the LLM judge only if its agreement with humans is ≥ human–human agreement. This is the gap wshobson admits ✅.
- Publish all disagreements.
- Recruiting volunteer senior raters is ⚠️ untested. Plan for it early, for example via community calls or university partners.

**Pre-registered goal.** Commit a `PREREGISTRATION.md` with a git tag, or an OSF pre-registration ⚠️ (OSF not checked), *before* any treatment run. It fixes:
- **Primary metric:** mean task score per role, on a 0–1 scale.
- **Primary hypotheses** ⚠️ (proposal):
  - H1: C − A ≥ **+10 pp** on the pooled score.
  - H2: C ≥ B (non-inferiority margin −2 pp) on **every** shipped role.
  - H3: C − D > 0 (procedure beats persona).
- **Analysis:** paired bootstrap CIs by task; a mixed-effects logistic model with task and run random effects for blockers.
- **Rules:** all roles reported, including losses. No task removed after unblinding without a logged reason.
- **Secondary metrics:** tokens and wall time (expect +cost; report it).

**Contamination and leakage:**
- Keep a private held-out split.
- Seal references.
- Rotate seeded defects.
- Never put graders inside the agent's sandbox (SWE-Bench Pro Verified lesson ✅).

---

## 4. Portability

### 4.1 Native SKILL.md (Agent Skills) support

The open standard lives at [agentskills.io](https://agentskills.io) (spec + client list). Its showcase source lists **46 clients** ✅ ([clients.jsx](https://github.com/agentskills/agentskills/blob/main/docs/snippets/clients.jsx)). Anthropic says it donated the standard to the Agentic AI Foundation and that 70+ platforms have integrated it 🔸 ([announcement](https://www.anthropic.com/news/donating-agent-skills-to-the-agentic-ai-foundation), page live ✅, text not re-read).

| Agent | Docs | Where skills live | How they load and trigger |
|---|---|---|---|
| **Claude Code** | [code.claude.com/docs/en/skills](https://code.claude.com/docs/en/skills) ✅ | `.claude/skills/<name>/SKILL.md` (+ plugins) | Description-matched auto-invocation, or `/name`; `disable-model-invocation` blocks auto use; dynamic context injection with `` !`cmd` `` ✅. **Hooks** (`PreToolUse` can block; `Stop`, `SubagentStop`) give *real* gates ✅ ([hooks](https://code.claude.com/docs/en/hooks)) |
| **Codex** (CLI/IDE/app) | [developers.openai.com/codex/skills](https://developers.openai.com/codex/skills) ✅ | `.agents/skills` from cwd up to repo root; `~/.agents/skills` 🔸 | Starts with name/description/path only and reads SKILL.md when chosen. Implicit (by description) or explicit (`$skill`, `/skills`). `allow_implicit_invocation` 🔸 |
| **Gemini CLI** | [geminicli.com/docs/cli/skills](https://geminicli.com/docs/cli/skills/) ✅ | `.gemini/skills` or `.agents/skills` 🔸 | Metadata at start; the agent calls `activate_skill`, and **the user is asked permission** 🔸. Now enterprise-focused (§5) ✅ |
| **Antigravity (incl. CLI `agy`)** | [antigravity.google/docs/skills](https://antigravity.google/docs/skills) ✅ (live) | `.agents/skills` (legacy `.agent/skills`), parent folders up to repo root 🔸 | Auto by description, or `/<skill-name>` 🔸 |
| **Cursor** | [cursor.com/docs/context/skills](https://cursor.com/docs/context/skills) ✅ | `.cursor/skills`, `.agents/skills`; **also reads `.claude/skills` and `.codex/skills`** 🔸 | Discovered at startup; the agent decides by context 🔸 |
| **GitHub Copilot** (CLI, cloud agent, code review, VS Code / Visual Studio / JetBrains agent mode) | [About agent skills](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) ✅ | `.github/skills`, `.claude/skills`, `.agents/skills`; `~/.copilot/skills` 🔸 | `gh skill` install/publish (public preview) 🔸 |
| **VS Code** | [agent-skills](https://code.visualstudio.com/docs/copilot/customization/agent-skills) ✅ | — | — |
| **Windsurf (Cascade)** | [docs.windsurf.com/…/skills](https://docs.windsurf.com/windsurf/cascade/skills) ✅ | `.windsurf/skills`, global and system paths 🔸 | Progressive disclosure; @mention 🔸 |
| **Cline** | [docs.cline.bot/features/skills](https://docs.cline.bot/features/skills) ✅ | — | Sees names and descriptions (~100 tokens per skill at startup) and activates via a skills tool; body < 5k tokens recommended ✅ |
| **OpenCode** | [opencode.ai/docs/skills](https://opencode.ai/docs/skills/) ✅ | — | ⚠️ not read |
| Others in the showcase ✅ | — | — | Junie, OpenHands, Goose, Amp, Roo Code, Kiro, Factory, Letta, TRAE, Tabnine, Qodo, Mistral Vibe, Snowflake Cortex Code, Databricks, Pulumi Neo, Spring AI, Laravel Boost, and more |

### 4.2 Agents that need an adapter

| Target | Adapter | Source |
|---|---|---|
| **Aider** | No native skills 🔸. Generate a `CONVENTIONS.md` and load it with `--read` or `read:` in `.aider.conf.yml` | [aider conventions docs](https://aider.chat/docs/usage/conventions.html) ✅ (live) 🔸 (details) |
| **Continue** | Rules directory | [Continue rules](https://docs.continue.dev/customize/deep-dives/rules) ✅ (live). One source claims Continue was discontinued in June 2026 ⚠️ **unverified** |
| **Cursor (older versions) / any rules-only tool** | `.cursor/rules/*.mdc` and/or **AGENTS.md** | [Cursor rules](https://cursor.com/docs/context/rules) ✅ (live) |
| **Tools that only read AGENTS.md** | AGENTS.md index that points to skill files | [agents.md](https://agents.md/) ✅ (live; full supporter list not extracted ⚠️) |
| **Local models via Ollama** | Use a harness that supports skills (Codex `--oss`, OpenCode, Goose, Cline…). For raw chat, compile one **plain system prompt** per role (core + role, short) | [Ollama + Codex](https://docs.ollama.com/integrations/codex) ✅ (live) 🔸 |
| **ChatGPT / web chat** | ChatGPT is in the skills showcase ✅. Otherwise use the plain-prompt export | — |

**Practical canonical layout** ⚠️ (design inference from the docs above):
- Author once in `.agents/skills/` (read by Codex, Copilot, Cursor, Gemini CLI and Antigravity 🔸).
- Mirror to `.claude/skills/` (Claude Code; also read by Cursor and Copilot).
- Mirror to `.windsurf/skills/`.
- Generate `AGENTS.md`, `.cursor/rules/*.mdc`, `CONVENTIONS.md` and `prompts/<role>.txt` from the same source.

---

## 5. Running it for free

### 5.1 What is actually free (2026-11-24)

| Option | Free? | Limits | Notes |
|---|---|---|---|
| **Claude Code on your Pro plan** | Included in Pro ($20/mo) ✅ | **Five-hour session limit + weekly limit, shared with claude.ai** ✅. Exact token or message numbers are **not published**; usage varies with message length, files and model ✅. Wrap-up allowance once per week on Pro ✅. Reported changes: 5-hour limits doubled on 2026-05-06; weekly +25% over the pre-May baseline 🔸 | Your normal chat use eats into the benchmark budget. No API key needed for `claude -p` ⚠️ (standard Claude Code usage; check current terms). |
| **Gemini CLI** | **No longer free for individuals.** Free access and Google AI Pro/Ultra moved to **Antigravity CLI on 2026-06-18** ✅ ([README banner](https://github.com/google-gemini/gemini-cli)) | The quota doc still lists 1,000 requests/day for a Google account ✅, which **conflicts** with the banner. Unpaid Gemini API key: **250 requests/day, Flash only** ✅ ([quota doc](https://github.com/google-gemini/gemini-cli/blob/main/docs/resources/quota-and-pricing.md)) | The README says not to use Gemini CLI to benchmark Gemini 4+ ✅ |
| **Antigravity CLI** | Free individual plan 🔸 | Weekly quota; **numbers not published** 🔸 | Supports SKILL.md (§4) 🔸 |
| **Codex** | Free plan = GPT-6 Luna **in the desktop app**, "subject to rollout" ✅. **CLI starts at Plus** ✅ ([pricing](https://developers.openai.com/codex/pricing)) | — | Codex CLI can run **local models via `--oss` + Ollama** ✅ (docs live). Reportedly no ChatGPT login needed 🔸 |
| **OpenCode + Zen free models** | Several models free for a limited time ✅ ([console models](https://opencode.ai/docs/console/models)) | Rate limits ⚠️ | **Several collect your data to improve models** (e.g. Big Pickle, Tidepool, Iceman) ✅. Fine for public benchmark tasks, not for private code. Some are zero-retention (DeepSeek V4.1 Flash Free, Hy4 flash Free) ✅ |
| **OpenRouter `:free` models** | Yes | 20 req/min; **50 req/day** until $10 of credit has been bought 🔸 | Good for cross-family judges |
| **GitHub Models** | Free, rate-limited ✅ ([docs](https://docs.github.com/en/github-models/use-github-models/prototyping-with-ai-models)) | Per-model RPM/RPD; numbers 🔸 (e.g. 15 RPM / 150 RPD for low tier) | — |
| **Ollama Cloud** | Pricing changed 2026-08-31; small monthly free usage for starter models 🔸 | ⚠️ | [ollama.com/pricing](https://ollama.com/pricing) live ✅, not read |
| **Local Ollama on this laptop** | Free | **i7-1165G7, 15.7 GB RAM, Intel Iris Xe, no CUDA GPU; Ollama not installed** ✅ (measured) | Realistic: ~4–8B quantised models on CPU, slowly ⚠️. gpt-oss:20b is the usual "16 GB" pick 🔸, but alongside an agent harness on 16 GB *system* RAM it is likely impractical ⚠️ |

### 5.2 Which local models handle long checklists

- **No source gives a reliable local-model ranking for long instruction lists.** Ollama "best model" blogs are SEO-grade and inconsistent 🔸. They often recommend Qwen-family coders, Devstral and gpt-oss ([example](https://www.morphllm.com/best-ollama-models)) 🔸.
- The peer-reviewable evidence is about *frontier* models. Even the best reach only 68% at 500 instructions, with smaller and non-reasoning models degrading faster and favouring early instructions ([IFScale](https://arxiv.org/abs/2507.11538) ✅).
- **Design consequence:**
  - Keep any single checklist short (≤ ~10 active items ⚠️).
  - Put critical items first and last ([Lost in the Middle](https://arxiv.org/abs/2307.03172) ✅).
  - Move enforcement into scripts, so small models only need to *run* a check, not remember it.
  - Measure local models with a mini IFScale-style test inside SeniorBench.

### 5.3 How much benchmark fits in the free budget (estimate)

> **Superseded (2026-11-24).** The table below was the pre-measurement guess. It was about 10–50× too pessimistic. The measured numbers are in **§9**.

⚠️ **Everything in this subsection is an assumption.** Replace it after a one-week calibration: run 5 fixed tasks, then read the usage percentage in Settings > Usage.

| Item | Assumption |
|---|---|
| Claude Code task-runs per 5-hour window (agentic task, ~20–60 model turns, mid-size model) | 5–15 ⚠️. A third-party blog quotes ~45 *prompts* per window 🔸, but agent runs use many turns each |
| Usable windows per week before the weekly cap | ~4–8 ⚠️ (minus your own chat use) |
| **Claude Code runs per week** | **~30–100** ⚠️ |
| Full design: 30 roles × 10 tasks × 3 conditions (A/B/C) × 3 runs | 2,700 runs, so **27–90 weeks** on Pro alone. Not feasible |
| Pilot: 5 roles × 6 tasks × 5 conditions (A–E) × 2 runs | 300 runs, so **3–10 weeks** on Pro ⚠️ |
| Judges via free APIs (3-judge panel; LLM-rubric part only) | OpenRouter 50/day ≈ 16 judged runs/day; add GitHub Models and zero-retention OpenCode models for more 🔸⚠️ |

**Recommended tiering** ⚠️:
- **Tier 1 (breadth):** all roles and tasks, with deterministic graders only, run on free harnesses and models (Codex `--oss`/OpenCode + free or local models).
- **Tier 2 (headline):** Claude Code on Pro for the pilot roles at full A–E conditions.
- **Tier 3 (audit):** human ratings on a sample.
- Rotate roles weekly, the same way alirezarezvani rotates nightly ✅.

---

## 6. Market

### 6.1 Demand signals

**Category stars:** ✅
- mattpocock/skills 331,669
- obra/superpowers 325,383
- affaan-m/ECC 309,762
- multica-ai/andrej-karpathy-skills 235,364
- anthropics/skills 199,620
- msitarzewski/agency-agents 169,982
- garrytan/gstack 142,504
- addyosmani/agent-skills 120,066

The *role-based senior* niche specifically: alirezarezvani/claude-skills (30,383) and VoltAgent subagents (26,750) ✅.

**npm installs, last 30 days to 2026-11-22:** ✅
- `skills` (skill installer CLI): **22,963,078**
- `@openai/codex`: 113,461,360
- `@anthropic-ai/claude-code`: 68,958,532

Downloads include CI and repeat installs, so they are not unique users ⚠️.

**Standard adoption:** 46 listed clients ✅; "70+ platforms" per Anthropic 🔸.

**Trust problem (an opportunity):** "ClawHavoc", in which nearly 1,200 malicious skills reached a major marketplace and exfiltrated keys and wallets ([SoK, arXiv 2602.20867](https://arxiv.org/abs/2602.20867) ✅). Auditable, network-free scripts are a selling point.

**Discussion volume** (HN, Reddit, X) was **not researched** ⚠️.

### 6.2 Junior-role decline (why "senior in a box" resonates)

- **Indeed Hiring Lab, Q1 2026:** entry-level postings are **4.5%** of software-development postings, the lowest of any sector; senior-level postings are **69.3%**, the highest ✅ ([source](https://www.hiringlab.org/2026/07/23/the-labor-market-is-tilting-toward-seniority/)). Senior roles drove 71% of the posting rise from May 2025 to May 2026 🔸.
- **SignalFire State of Talent 2026:** new-grad and entry-level hiring is down **~65% at Tech Majors** and **~76% at early-stage startups** vs 2019. Total big-tech hiring is 25% below 2019, and engineers are 55% of hires ✅ ([source](https://www.signalfire.com/blog/signalfire-state-of-talent-report-2026)). The 2019 baseline was a boom year 🔸.
- **Stanford Digital Economy Lab, "Canaries in the Coal Mine?"** (ADP payroll data):
  - Workers aged 22–25 in the most AI-exposed occupations saw a **16% relative employment decline** 🔸.
  - Software developers aged 22–25 saw a drop of ~20% since late 2022 🔸.
  - A later Lab note says several factors drive this, not AI alone 🔸 ([project](https://digitaleconomy.stanford.edu/publication/canaries-in-the-coal-mine/)).
- **Counter-signal:** NACE projects +5.6% new-grad hiring for the Class of 2026 🔸.

### 6.3 What would make it the most-starred pack in its category

These are recommendations, not facts ⚠️:
1. **Lead with numbers no one else has.** A public, pre-registered SeniorBench leaderboard that includes the competitors (conditions A/B/C), with raw traces downloadable. Today the niche's top pack runs 6 behaviour cases ✅.
2. **Show the ablations.** "Persona-only adds X; our procedures add Y; our gates add Z." This turns the research in §3 into a story.
3. **One-command, every-agent install.** Use the `skills` CLI ecosystem (23M monthly downloads ✅) plus adapters for Aider and local models.
4. **Free reproducibility.** "Run the benchmark yourself with no API key" is rare and fits the brief.
5. **Visible trust.** No network in scripts, every command CI-tested, signed releases ⚠️. This answers the ClawHavoc concern ✅.
6. **Fewer roles, all proven.** Publish a role only after it passes its gate. "Every role here beat the baseline" is a stronger launch line than "400 skills".
7. **Launch timing and story.** Tie the launch to the junior-hiring data in §6.2, aimed at juniors and at teams adopting agents.

---

## 7. Recommendation

### 7.1 Architecture

```
seniorgate/                      (name TBD)
├── core/                        Senior core: always loaded, SHORT (≤ ~1 page)
│   └── SKILL.md                 clarify → plan → implement → verify → evidence report
│                                (C1, C9, C10 from §2.2; "no claims without evidence")
├── roles/<family>/<role>/       One focused skill per role (≤3 reference modules, per SkillsBench)
│   ├── SKILL.md                 procedures + senior decision points, NOT persona text
│   ├── references/              loaded on demand (progressive disclosure)
│   └── checks/                  role gates: wrappers over OSS linters/tests + exit codes
├── addons/<framework>/          Next.js, .NET, Django/FastAPI, dbt, Airflow, Terraform, K8s,
│                                ROS 2, Godot/Unity, n8n … loaded only when detected
├── gates/                       Cross-cutting gates (tests run, secrets, migrations, a11y…)
│   └── hooks/                   Claude Code hooks (PreToolUse/Stop) where supported
├── adapters/                    Generated: .agents/ .claude/ .windsurf/ .github/ skills,
│                                AGENTS.md, .cursor/rules/*.mdc, CONVENTIONS.md, prompts/*.txt
└── bench/                       SeniorBench: tasks, graders, controls, preregistration, results
```

Design rules, each tied to evidence:

| Rule | Evidence |
|---|---|
| No persona preambles | §3.1 persona studies ✅ |
| Focused skills (≤3 modules per role) | SkillsBench ✅ |
| Short active checklists; critical items first and last | IFScale ✅, Lost in the Middle ✅ |
| Enforcement lives in scripts and hooks, not prose | 2607.27250: failures are skill, not knowledge ✅; superpowers gates ✅ |
| Every documented command is executed in CI | alirezarezvani mismatch ✅ |
| Measure cost, not just quality | +20% context cost finding ✅ |

### 7.2 Build order that keeps every role at peak quality

1. **Phase 0, benchmark first.**
   - Build the SeniorBench harness, grader controls (reference, inert, lazy, adversarial), judge panel and human-audit protocol.
   - Write `PREREGISTRATION.md` and tag it.
   - Calibrate the Pro budget (§5.3).
2. **Phase 1, core + 3 pilot roles from different families.**
   - Candidates: **Backend**, **Data engineer**, **DevOps/IaC**. They have the strongest deterministic graders ⚠️.
   - Run all five conditions (A–E). Iterate until the pre-registered bar is met. Publish, including failures.
3. **Phase 2, expand one family at a time.**
   - Order: software → infra → data → AI/ML → other ⚠️.
   - **Per-role release gate:** C − A ≥ the pre-registered margin, C ≥ B, no task regression larger than a threshold, the human audit passes, and all commands pass CI.
   - A role that fails the gate stays unreleased.
4. **Phase 3, framework add-ons.** Each add-on is benchmarked as role + add-on vs role alone.
5. **Phase 4, adapters and cross-agent runs.**
   - Cover Codex/OpenCode (free and local models), Cursor, Copilot and Antigravity, using Tier-1 deterministic grading.
   - Publish a per-agent compatibility matrix.
6. **Ongoing.**
   - Weekly rotation re-runs.
   - Later, an automated skill-optimisation loop (Skill∞-style) as a measured experiment ✅.

### 7.3 Risks

| Risk | Why it matters | Mitigation |
|---|---|---|
| **Free compute is too small** | Gemini CLI is no longer free ✅; Codex CLI needs Plus ✅; Pro caps are unpublished and shared ✅; the laptop can't run big models ✅ | Tiered benchmark (§5.3); deterministic-first grading; publish the rotation schedule |
| **Skills can hurt** | SkillsBench saw tasks regress 🔸; context files add cost and don't raise success ✅ | Per-task regression tracking; condition E ablation; keep core tiny |
| **Judge bias / invalid judge** | Self-preference ✅; unvalidated judges common ✅ | Cross-family panel, structured rubric, human κ, rule-first weighting |
| **Contamination / reward hacking** | SWE-Bench Pro leakage ✅ | Fresh seeded tasks, sealed references, private split |
| **Scope vs "peak quality"** | 25–35 roles at peak is a multi-month effort ⚠️ | Release gate per role; fewer, proven roles first |
| **Licensing** | Commons Clause (borghei) ✅, CC-BY-SA (trailofbits) ✅ | Original content; record provenance per file |
| **Data privacy on free models** | Some free models train on your data ✅ | Only public benchmark repos on those models; zero-retention models for anything else |
| **Platform churn** | Paths and plans changed during 2026 (Gemini → Antigravity ✅; Ollama pricing 🔸) | Adapter generator + CI smoke test per agent |
| **Supply-chain trust** | ClawHavoc ✅ | No network calls in scripts, pinned deps, signed releases ⚠️ |
| **Volunteer human raters** | Needed for validity ⚠️ | Recruit early; small stratified samples; publish the rater guide |

### 7.4 Candidate names

Checked 2026-11-24 ✅:
- GitHub: user/org lookup and repository-name search.
- PyPI: `/pypi/<name>/json`.
- npm: registry.

Trademark search was **not** done ⚠️.

| Name | PyPI | npm | GitHub user/org | Repos with that exact name | Fit |
|---|---|---|---|---|---|
| **SeniorGate** (`seniorgate`) | free ✅ | free ✅ | free ✅ | 0 ✅ | "Senior" + the gates that set it apart |
| **LadderSkills** (`ladderskills`) | free ✅ | free ✅ | free ✅ | 0 ✅ | Ties the pack to public career ladders (§2) |
| **SeniorKit** (`seniorkit`) | free ✅ | free ✅ | free ✅ | 0 ✅ | Simple and broad |
| *Benchmark:* **SeniorBench** (`seniorbench`) | free ✅ | free ✅ | free ✅ | 0 ✅ | Pairs with any of the above |

Names I rejected:
- `rolecraft`: npm taken; repo with 99★ ✅.
- `craftgate`: PyPI taken; GitHub user exists ✅.
- `levelset`, `gradeup`, `skillladder`: crowded ✅.

---

## 8. Gaps and things to verify before Phase 1

- Read the full text of SkillsBench v-latest (task list, negative-delta tasks, SE-domain numbers). Only the abstract was checked ✅.
- Get Claude Pro weekly capacity in tokens. This is unpublished, so it has to be measured.
- Antigravity CLI free quota (unpublished), and whether `agy` can run headless for benchmarking ⚠️.
- Whether Codex `--oss` truly needs no login ⚠️.
- OpenRouter free limits on the official page (it rendered as a template) 🔸.
- Competitor files I did not read: wshobson role skills, gstack, ECC, mattpocock, awesome-copilot agents.
- A full AGENTS.md supporter list ⚠️.
- Job-board counts for the "missing roles" ⚠️.
- HN/Reddit demand signals ⚠️.
- Trademarks for the candidate names ⚠️.

---

## 9. Measured results (Phase 1, 2026-11-24)

These numbers were measured this session on the user's Claude Pro plan. Each row says how it was measured.

### 9.1 Claude Pro capacity

**Method:**
- Every run used headless Claude Code 2.1.322 with `--model sonnet` (claude-sonnet-5-5), isolated (no skills, no MCP, no user settings).
- Plan usage was read from the desktop app's usage API (`5-hour limit` and `Weekly · all models`, both as **whole-number percentages**) before and after each batch.
- The cost of each run is Claude Code's own list-price-equivalent `total_cost_usd`. That figure is not billed on Pro; it is used only as a measure of compute.

| Batch | Runs | Avg turns | List-price compute | 5-hour window | Weekly |
|---|---|---|---|---|---|
| Capacity test: 10 short fix-the-bug tasks ([bench/capacity/](bench/capacity/)) | 10 (10/10 solved) | 5 | $0.134 total ($0.013/run) | 24% → 25% | 75% → 75% |
| Condition A on dev, harness v1 (invalid, see BUILD_LOG) | 30 | 6.2 | $1.45 | 50% → 58% (includes ~6 of my own tool calls) | 78% → 79% |
| Condition A on dev, harness v2 (valid) | 30 | 5.0 | $1.13 ($0.038/run, 21 s/run) | 58% → 67% (includes my grader-fix work) | 79% → 81% (same) |
| Cleanest single batch: 10 backend dev runs | 10 | 5.9 | $0.42 | 50% → 52% (includes 2 of my calls) | 78% → 79% |

**What this means.** These are upper bounds, because the percentages are whole numbers and my own Opus calls in the same window are included:
- **5-hour window ≈ $20+ of list-price Sonnet compute,** which is ≈ 450+ dev-size agent runs (about 5 turns each).
- **Weekly limit ≈ $100–300 of list-price compute,** which is ≈ 2,500–7,500 dev-size runs if nothing else uses the plan.
- **The real bottleneck is authoring, not running.** Writing benchmark tasks and skills in an Opus conversation used ~1.3% of the 5-hour window per hand-written task, against ~0.25% per agent run. This session's own work used about 6–7 points of the weekly limit.
- **Planning figure for a full pilot confirmatory run:** 60 test tasks × 5 conditions × 3 runs = 900 runs. That is ≈ $35–60 of list-price compute, or ≈ 2–3 five-hour windows and ≈ 15–40% of one week. **It fits in one week.**
- Harder test tasks (see §9.4) will cost more per run. Budget 3× until measured.

### 9.2 Antigravity CLI headless, free

- **Headless mode is documented:**
  - `agy -p "<prompt>"` (aliases `--print`, `--prompt`);
  - `--output-format json|stream-json` (JSON includes token usage);
  - `--json-schema`;
  - `--dangerously-skip-permissions`, or scoped `permissions.allow` rules in `~/.gemini/antigravity-cli/settings.json`.

  ✅ [Headless docs](https://antigravity.google/docs/cli/headless.md)
- **The free plan includes the CLI** ("Access to all product features, such as scheduled tasks and the CLI"):
  - "a meaningful quota, refreshed weekly";
  - "a weekly rate limit";
  - Gemini 4 Hydrogen, plus Gemini 3.8 Flash until 2026-11-30;
  - limits are "primarily determined by available capacity".

  ✅ [Plans](https://antigravity.google/docs/plans.md)
- **Catch for automation.** Headless mode uses cached credentials: "Authenticate once with an interactive `agy` session first". In a non-interactive environment with no cached credentials, it exits with `authentication required` ✅. So the user must sign in interactively once on this machine. After that, scripted runs should work.
- **Not tested end to end.** Installing agy is a download that needs the user's approval. The free weekly quota size is unpublished, so it must be measured the same way as §9.1. ⚠️

### 9.3 Codex `--oss` without a login

- **Documented behaviour:**
  - `codex --oss` (and `codex exec --oss`) runs against a local "open source" provider, Ollama or LM Studio.
  - The provider is chosen with `--local-provider` or `oss_provider = "ollama"` in config.
  - "If neither is set, the interactive CLI prompts you to choose; `codex exec` exits with an error". So **headless runs must set `oss_provider`**.

  ✅ [Codex advanced config](https://developers.openai.com/codex/config-advanced.md)
- **No API key in the provider definition.** The built-in local Ollama provider example has only `base_url = "http://localhost:11434/v1"`, with no `env_key` ✅. Ollama's docs say a ChatGPT/Ollama sign-in is needed only for Ollama's web-search service and cloud models ✅ ([Ollama + Codex](https://docs.ollama.com/integrations/codex.md)).

  This *implies* local `--oss` runs need no login. **Not empirically verified:** Codex CLI and Ollama are not installed here, and testing needs a multi-GB model download that requires the user's approval. ⚠️
- **Hardware caveat** (measured, §5.1): this laptop has 16 GB RAM and integrated graphics. Ollama's guide asks for a ≥64k context for Codex ✅, which is heavy for CPU-only small models. Expect slow, weak runs. Useful for adapter smoke tests, not for headline numbers.

### 9.4 First baseline (condition A, dev split): a ceiling-effect warning

| Role | Tasks | Mean score (A) | Tasks at 1.0 |
|---|---|---|---|
| Backend | 10 | 0.93 | 6 |
| Data engineer | 10 | 0.95 | 7 |
| DevOps | 10 | 0.81 | 4 |
| **All** | 30 | **0.90** | 17 |

Sonnet 5.5 with no skill already scores 0.90 on the dev split. The pre-registered goal of C − A ≥ +10 pp is therefore **arithmetically impossible on tasks this easy**.

**The test split must be built with headroom:**
- more senior traps per task;
- less explicit tickets;
- larger codebases;
- cross-cutting consequences.

It also needs a screening rule, registered as PREREG Deviation 3. Most of the baseline's misses were exactly the senior behaviours the benchmark targets:
- no regression test that catches the original bug (6 of 30 tasks);
- no server-side page-size cap;
- no null-key quality gate;
- paging alerts without `for:` durations and runbooks;
- staging sharing prod's state;
- missing the hard-coded AWS partition in a Terraform PR review;
- padded reviews (more than 5 findings).

(Source: `bench/results/A_dev.jsonl`, generated by `python -m seniorbench.report`.)
