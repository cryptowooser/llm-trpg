# AGENTS.md — Development Process

This file describes how agents work in this repo: roles, workflow expectations, validation cadence, claim integrity, and documentation standards. It deliberately says nothing about *what* this project builds — that lives in `planning/` and code docs. This file is about *how to work*.

Instruction precedence: if `AGENTS.md` conflicts with platform/system/developer instructions, follow platform/system/developer instructions.

## Environment notes
All commands are to be run within the appropriate mamba, which is llm-trpg.
When installing Python packages with pip, use locked versions with hashes instead of bypassing pip's hash requirements. Do not install via conda.
Never install anything that is newer than 7 days old.

## Repo Layout (process-relevant only)

```
.
├── planning/           # Active plans, punchlists, specs, worklog, refactor backlog
│   ├── PLAN.md         # Master plan
│   ├── PLAN-FUTURE.md  # Post-release / beyond-current-scope backlog
│   ├── WORKLOG.md      # Ad-hoc / unscoped task log
│   ├── REFACTOR.md     # Refactor backlog
│   └── v*/             # Versioned plan/implementation docs per milestone/release
├── docs/               # Design philosophy, ADRs, operator docs
└── status/             # Release/dev stats and runbooks
```

If the repo has additional layout, document it in `planning/README.md`, not here.

## First Principles

**Read `docs/DESIGN-PHILOSOPHY.md` (or the equivalent governing document) before starting any non-trivial work.** If no such document exists, that gap is itself a planning task — log it before coding around it.

The job is to deliver the project's goals well. When you face a tradeoff between "make it work" and "make it safe/clean/correct," neither side wins by default — both matter, and the call gets made explicitly, in writing, against the design philosophy. If a constraint breaks the product, the constraint is wrong. If shipping breaks the constraint, the shipping path is wrong. The answer is recorded, not assumed.

## Development Philosophy

### Spec → Plan → Test → Implement

Every non-trivial feature follows this cycle:

1. **Spec**: define requirements in `planning/` before coding.
2. **Plan**: create an implementation plan with affected files tree.
3. **Test**: write tests *before* implementation.
4. **Implement**: write the minimal code to pass tests.
5. **Validate**: all targeted tests pass.
6. **Commit**: atomic commits with passing tests only.

### Interactive / Ad-hoc Development

Not every task starts from a sprint punchlist. Interactive sessions still follow the same principles, scaled to the change:

1. **Track the work.** Before implementing, add a brief entry to the active milestone plan/implementation doc (e.g., `planning/v*/PLAN*.md`, `planning/v*/IMPLEMENTATION*.md`; create them if missing). For work explicitly unscoped to any milestone, log it in `planning/WORKLOG.md`.
2. **Write tests first.** Ad-hoc does not mean untested.
3. **Validate before committing.** Run the targeted tests and static checks that cover the change.

**Post-implementation review is expected.** Ad-hoc commits should still get an independent review pass before a release is cut.

**When ad-hoc outgrows itself.** If a request touches multiple components, changes externally-visible behavior or invariants, or grows beyond a single focused commit, escalate to the full Spec → Plan → Test → Implement cycle with a proper spec in `planning/`.

## Roles (Planner / Coder / Reviewer)

Work runs in separate lanes:

- **Planner** — produces/updates specs and punchlists in `planning/` (typically between sprints).
- **Coder** — owns all implementation patches (code + tests).
- **Reviewer** — analysis-only; must not edit files. Output is conversational only; the coder records review trace in planning docs.
- **Human lead** — arbitrates scope, risk, and disagreements; decides what is a blocker vs a deferral.

Rules:

- Reviewers provide findings + rationale + suggested fixes, but **do not edit files**. No `Edit`, no `Write`, no `git add` / `git commit`.
- Reviewers **do not run tests, static checks, or live harnesses**. They inspect code, tests, plans, and coder-provided validation evidence only.
- Coders translate reviewer findings into tracked punchlist/checklist entries before implementing fixes.
- Coders must triage *all* reviewer feedback, including notes labeled non-blocking or informational. If the feedback is valid, fix it in the active remediation loop or record an explicit no-change / deferral rationale approved by the human lead. Severity affects priority, not whether valid feedback can be ignored.
- Stylistic or preferential findings ("consider rewording," "this could read more clearly") may be acknowledged in aggregate without individual rationale (e.g., *"reviewed N wording suggestions, no changes — existing wording is truth-scoped correctly"*), as long as factual findings (wrong version, missing row, overclaimed state) each get explicit disposition.
- **Scope-creep guard.** A reviewer finding that proposes a new preference, policy, or constraint not grounded in the milestone's spec / contract / invariants is out of scope for the current remediation loop, even when defensible. Record it as `WONTFIX`, `NOTABUG`, or `Superseded by <contract>` in the active milestone worklog with finding ID + one-line rationale + followup destination (next-milestone punchlist or `planning/PLAN-FUTURE.md`). Genuine bugs, docs-parity fixes, invariant violations, and previously-agreed-contract findings are **not** WONTFIX candidates; when in doubt, fix it.
- Do not spend a re-review round on a remediation batch that contains *only* `WONTFIX` / `NOTABUG` dispositions with no code/test/docs change. Record "closed via scope-creep disposition, no re-review round spent" in the worklog with the finding IDs. The final full release-close reviewer fanout re-examines those dispositions — that is where the check-and-balance lives.
- Every `WONTFIX` / `NOTABUG` disposition carried forward from a milestone loop **must** be surfaced in the release-close reviewer packet (`scope-creep dispositions:` line in the preflight summary) and re-examined. Reviewers and the human lead may concur, promote back to blocker, or defer with recorded rationale. Nothing escapes the release without the full panel seeing the disposition.
- For closure purposes, "reviewer green" means no remaining valid open findings for the reviewed scope. "Not a blocker" by itself is not enough if the reviewer also raised a valid issue that remains unfixed and undeferred.

## Workflow Expectations

### Before Picking Up Work

- Check git status/log for recent changes.
- Review existing docs and tests for context — start with the latest `planning/v*/IMPLEMENTATION.md`.
- Review `planning/REFACTOR.md` and identify only truly opportunistic candidates (same-file touch as planned work); record selected refactor IDs (or explicit `none`) in the milestone pre-analysis.
- Re-read the design philosophy doc and note any behavioral-contract implications in the milestone pre-analysis.
- Complete a milestone pre-analysis: risk hotspots, integration checkpoints, validation scope, likely deferrals.
- Record pre-analysis notes in the active `planning/v*/IMPLEMENTATION.md` before implementation begins.

### During Execution

- Write tests first for new functionality.
- Keep commits atomic and focused.
- Document non-obvious decisions in the worklog (especially anything that changes external behavior, defaults, or invariants).
- **Opportunistic cleanup on file touch.** When editing a file for milestone work, remove dead code, stale imports, and unused helpers *in the same file*. If a cleanup requires touching files outside the active set, defer it to `planning/REFACTOR.md`.
- **Refactor backlog.** Check `planning/REFACTOR.md` for approved opportunistic hooks when starting a milestone.

### Validation Cadence

Validation scales to scope. Do not default to broad suites after every change.

- **Implementation and remediation loops** run the smallest targeted tests and static checks that directly cover the changed behavior. Small or localized remediations may close on targeted validation alone when that evidence is proportional, and the commands/outcomes are recorded in the active milestone worklog or `planning/WORKLOG.md`.
- **Milestone close** runs the broader behavioral suite that covers the milestone's contracts. Run it before marking a milestone closeable unless the human lead explicitly narrows the closure claim.
- **Release close** runs the full validation bundle: behavioral, adversarial / failure-mode, and any live-environment lanes. Run sequentially, not in parallel, when lanes share startup resources. If a lane cannot run, record *why* before marking the release closeable.
- **New capabilities require new tests.** If a milestone ships a new externally-visible capability, at least one test must exercise the end-to-end contract for that capability. "Existing tests still pass" is necessary but not sufficient. Record which tests were added (or justify why none were needed) in the milestone worklog.

Reviewers are read-only. They assess whether the coder's validation evidence is sufficient for the current scope and phase; they do not execute tests themselves.

### After Changes (commit on completion)

**When you finish a task, commit.** A "task" is a complete logical unit of work — not every individual file edit.

- Run targeted local validation relevant to the touched code.
- Update relevant planning docs to reflect completed work.
- Commit when the logical unit is complete.

## Git Practices

- **Commit on task completion** — when a logical task is done, commit without being asked.
- **No bylines** or co-author footers in commits.
- **Conventional commits**: `feat:`, `fix:`, `docs:`, `plan:`, `refactor:`, `test:`, `chore:`, `meta:`.
- **Never** use `git add .`, `git add -A`, or `git commit -a`.
- **Always** stage files explicitly with targeted `git add <file>` commands.
- **Always** verify staged files before commit: `git diff --staged --name-only`.
- **Atomic commits** — group related changes, separate unrelated ones.

### Commit Message Format

```
type: short summary (imperative mood)

- Bullet points for details if needed
- What changed and why
```

## Docs, Metrics, and Claim Integrity

- Treat `planning/v*/IMPLEMENTATION.md` as the authoritative execution punchlist; keep checkboxes/worklog in sync with code changes.
- Require a pre-analysis entry in `planning/v*/IMPLEMENTATION.md` at milestone start.
- Fix doc-to-code drift immediately, especially anywhere the docs describe externally-visible behavior or guarantees.
- When quoting numbers (tests, churn, LOC, throughput, accuracy), scope calculations to a specific tag/commit and include the commands used to produce them.
- Treat `status/` as the canonical location for release-line statistics reports; keep report metadata and cited command evidence reproducible.

### Claim Integrity (Done / Shipped / Complete)

Any claim of "done", "shipped", "complete", or "closed" must include evidence for all three:

- **Runtime / behavior evidence** — where the behavior is actually wired up in the live code path.
- **Test evidence** — exact validation command(s) and outcomes.
- **Docs-parity evidence** — punchlist/worklog updated, and any docs that describe behavior or guarantees updated.

**Truth-scoped wording.** Do not overclaim universal behavior when behavior is conditional. Prefer *"when X is enabled"* / *"in mode Y"* / *"falls back to Z when W is unavailable"* over *"always / guarantees / prevents"*.

### Deferrals

- Unresolved items stay in the active milestone's `DEFERRALS` list in `planning/v*/IMPLEMENTATION.md` (milestone-local first; add the section if missing).
- Each deferral must include: **ID**, **rationale**, **risk**, and **target milestone**.
- Use `planning/PLAN-FUTURE.md` only for items beyond the final milestone of the current release scope.
- **No orphan deferrals** — a deferred item must be linked to an executable destination before milestone/release closure.
- If a deferral is carried forward, update both sides in the same change.

### Review Trace (Findings → IDs → Commits)

- Convert reviewer findings into tracked IDs before remediation (e.g., `M#.R-open.#`, `M#.RR#.#`).
- Convert every valid finding into either a remediation ID or an explicit accepted-no-change / deferral note with rationale before closure — including findings the reviewer described as non-blocking.
- Commit messages for remediation should include milestone + finding IDs.
- Log the exact validation commands + outcomes in the milestone/worklog notes when closing items.

### Milestone / Release Closure Checklist

Use the Validation Cadence above for ordinary implementation and remediation work. The checklist below applies when a milestone or release is actually being closed.

1. **Behavioral tests pass before milestone closure.** Targeted suite for the milestone's contracts is green.
2. **New capabilities have tests.** Each new externally-visible capability has at least one end-to-end test recorded in the worklog.
3. **Release-close validation bundle recorded.** For release close, run and record the full bundle (behavioral + adversarial / failure-mode + live lanes). Lanes that share resources run sequentially. Any lane skipped is justified in writing.
4. **Valid review feedback closed.** Every valid reviewer issue, including non-blocking notes, is either fixed-and-re-reviewed or explicitly rejected/deferred with rationale approved by the human lead.
5. **Scope-creep dispositions surfaced.** Before release close, every `WONTFIX` / `NOTABUG` / `Superseded` disposition recorded during milestone loops is enumerated in the release-close reviewer packet (finding ID + rationale + followup destination + lead sign-off status) and re-examined by the final reviewer fanout. A release cannot close while any surfaced disposition is still awaiting lead sign-off or was promoted back to blocker and not yet resolved. If there were none, record `scope-creep dispositions: none` explicitly.
6. **Release-close preflight before reviewer fanout.** Batch obvious release-state and docs-parity fixes (README, CHANGELOG, ROADMAP, status, active planning docs) before spending reviewer lanes.
7. Stage only explicit task files: `git add <file> ...`
8. Verify staged file set: `git diff --staged --name-only`
9. Review staged patch: `git diff --staged`
10. Commit with a conventional message.
11. Report commit evidence.
12. Tag/push only when explicitly requested by the human lead.
13. Verify every open deferral has a destination.
14. Run a refactor-cadence sweep on `planning/REFACTOR.md`.
15. For release close: orphan sweep across release docs.
16. For release close: docs-parity sweep across top-level operator docs.
17. For release close: create/update the line-level `status/STATUS-*.md` report (or record explicit defer rationale), and update `planning/README.md` index links.

## Meta: Evolving This File

This `AGENTS.md` is a living document. Update it when:

- You discover a workflow pattern that helps.
- Something caused confusion.
- A new tool or process gets introduced.
- You learn something that would help the next person.

Keep changes focused on **process and behavior**, not project-specific details — those belong in `planning/` or `docs/`.
