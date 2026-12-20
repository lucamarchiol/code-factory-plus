---
name: to-tickets
description: "Piani di task e issue GitHub su conferma. Nessun avvio."
version: 0.2.0
author: lucamarchiol, Hermes Agent
platforms: [linux, macos]
license: MIT
metadata:
  hermes:
    tags: [technical-lead, planning]
---

<!-- Adapted from mattpocock/skills@8497ce434abe59d36dc159ef47d46b4f84912c4f / skills/engineering/to-tickets/SKILL.md. Copyright (c) 2026 Matt Pocock. MIT; see LICENSE. -->

# To Tickets · Code Factory +

Plan one approved scope at a time in the project language. Planning stops after the verified plan. Publishing GitHub issues is a separate, explicit request. No card, code, PR, assignment, dispatch or development offer. A request for status is read-only.

### 1. Technical-Engineering Breakdown

Solo Technical Lead. Use the role’s `factory` MCP server only for the selected private lab: `lucamarchiol/cf-lab-a` or `lucamarchiol/cf-lab-b`. If required tools or evidence are missing, stop and report the gap. `mcp__factory__status()` describes session capabilities, not the repository.

1. `mcp__factory__read_design(repository)` lists revisions. Require an unambiguous `mcp__factory__read_design(repository, revision)` with `approved_for_plan=true`. Use `publication.repository_id`, `publication.branch`, `publication.private` and `approved_commit`. Read each changed text with `mcp__factory__read_design(repository, revision, path)`. Consult `previous_revision`, relevant earlier texts and `mcp__factory__read_plan(repository, revision)` for prior plans. Omission is not deletion.
2. Use `mcp__factory__inspect_project` with `view="summary"` on that branch. Match identity, visibility and HEAD to the approval; pin `branch` and `commit` for `tree`, `file` with `path`, `issues` and `pulls`. Follow `next_page` via `page`. Check code, tests and human work. Open items do not establish closed or merged history. Report omissions; stop on material uncertainty or drift. Git differences guide inspection, they are not a backlog. Respect existing document paths. Use stable IDs where available, including changed parameters; distinguish replaced behavior from entirely new behavior. Do not revive superseded ADRs.
3. Describe technical impact, affected components, interfaces, migration, compatibility, regression risks and proof. Include only relevant documents. Reuse existing issue IDs. For each requirement assign a state: `add`, `modify`, `remove` (only explicit removal), `covered`, `in_progress`, `out_of_scope` or `uncertain`, and give evidence/reason. No task for the last four. Missing prior work outside this change is not an implicit mandate. Return architectural gaps to Architect, scope changes to the owner. Never guess a shared decision.

### 2. Task Decomposition


Break the work into **tracer bullet** tickets.

<vertical-slice-rules>

- Each slice cuts a narrow but COMPLETE path through every relevant layer (schema, API, UI, tests): vertical, NOT a horizontal slice of one layer
- A completed slice is demoable or verifiable on its own
- Each slice is sized to fit in a single fresh context window
- Any required prefactoring should be done first, with its own proof that behavior is preserved

</vertical-slice-rules>

Give each ticket its **blocking edges**: the other tickets that must complete before it can start. A ticket with no blockers is a candidate for admission, not authorization to run.

**Wide refactors are the exception to vertical slicing.** A **wide refactor** is one mechanical change (rename a column, retype a shared symbol) whose **blast radius** fans across the whole codebase, so a single edit breaks thousands of call sites at once and no vertical slice can land green. Don't force it into a tracer bullet; sequence it as **expand–contract**. First expand: add the new form beside the old so nothing breaks. Then migrate the call sites over in batches sized by blast radius (per package, per directory), each batch its own ticket blocked by the expand, keeping CI green batch to batch because the old form still exists. Finally contract: delete the old form once no caller remains, in a ticket blocked by every migrate batch. If no batch can land green independently, revisit the boundary with the Architect. Do not invent a shared integration branch or waive checks.

### 3. Shared contracts and cut review

Extract only binding cross-slice decisions from approved sources, not new technical choices. Use `skill_view(name="to-tickets", file_path="templates/contracts.md")` for names and `skill_view(name="to-tickets", file_path="templates/cut.md")` for the self-check. Store both inside the plan, not as writes to the project. Each affected task references contracts by ID. If two compliant implementations could disagree on a shared contract, refer that decision back to Architect.

Check every ordered pair: will the later task have to rework the earlier one? If yes, revise the split, merge tasks or make the contract explicit. Require zero expected rework before presenting the final plan. Explain merges, conflicts and cardinality; many slices warrant review, not an arbitrary limit. A real dependency is different from a scheduling conflict. Each task must have observable value or an independent demonstration. Verify coverage, avoid duplicate work and validate the dependency graph.

### 4. Persist and stop

Use `mcp__factory__plan_tasks(repository, revision, commit, breakdown, tasks)` with `commit` equal to `approved_commit`. All fields below are required. Use nonblank text, unique IDs and no duplicates within lists. `verification` describes proof, not commands to run now or fabricated evidence.

- `breakdown`: `scope` (text, including impacts and boundaries), `evidence` (nonempty list of source references), `changes` (nonempty list of `{id,state,reason}`), `contracts` (map of ID to rule; can be empty), `cut_review` (text with the actual pairwise check, conflicts, residual gaps and coverage).
- `tasks`: list of `{id,title,delivers,requirements,contracts,depends_on,acceptance,verification,context}`. `id`, `title`, `delivers` and `verification` are text. The other fields are lists of strings: actionable change IDs, declared contract IDs, blocking task IDs, observable criteria and minimal context references respectively. Only contract and dependency lists may be empty. Dependencies must resolve without cycles. Cover exactly the actionable changes; use `tasks=[]` when there are none. Preserve stable IDs without treating old plans as implementation evidence.
- Reread `mcp__factory__read_plan(repository, revision, plan_id)` using the returned ID. Match repository, revision, commit, breakdown, tasks, dependencies, `state=planned` and `started=false`. Report the plan ID and blockers, including a verified empty plan, and stop. Never imply that a stored plan ran or ask for execution permission.

### 5. Separate request: publish the plan as GitHub issues

Follow `cf-flow`. Reread the selected plan, check current approval, head and overlapping work. Never regenerate a plan to fix publication. Load `skill_view(name="to-tickets", file_path="references/AGENT-BRIEF.md")` for the self-contained brief. Compare `mcp__factory__preview_issues(repository, revision, plan_id)` with the plan. Show existing issues, `create`, `link` and risks. For preview alone, `empty` or `published`, stop without a consent request.

Only for requested publication with `state=preview`, show the exact `confirmation` once and stop. Require a separate identical human reply in the same verified Desktop session within 15 minutes. Never fabricate or replay consent. Only the Technical Lead may then invoke the plugin `publish_issues(repository, revision, plan_id)` once, with those three identifiers only. No MCP substitute or model-supplied session. If unavailable, changed or unverifiable, stop. Recheck `mcp__factory__preview_issues` with the same IDs even after `reconcile_required` or a lost response. Report verified issue numbers, URLs, dependencies and discrepancies. Never retry a write blindly; residual effects require fresh consent. No assignment, launch or merge.
