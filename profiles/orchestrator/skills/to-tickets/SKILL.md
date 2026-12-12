---
name: to-tickets
description: "Scomponi una specifica approvata in issue integrabili."
license: MIT
metadata:
  hermes:
    tags: [orchestrator, planning]
---

<!-- Adapted from mattpocock/skills@8497ce434abe59d36dc159ef47d46b4f84912c4f / skills/engineering/to-tickets/SKILL.md. Copyright (c) 2026 Matt Pocock. MIT; see LICENSE. -->

# To Tickets · Code Factory +

Plan one approved scope at a time. Use the project's language. Do not use this skill to implement features, operate a worker, or re-plan every time a check finishes. An existing issue being resumed belongs to `cf-flow`.

### 1. Gather context

Read the Architect handoff and the source specification at its **approved commit**, not a mutable branch tip. Verify the repository, approval for production, boundaries, unresolved items, acceptance criteria, checks and decisions. A conversation, a Wayfinder question or a draft is not an executable mandate. If the user asked only for a plan, stop before remote writes. Never create an issue just to hold the full specification.

### 2. Explore the codebase selectively

Use the project glossary, relevant ADRs, interfaces and test conventions. Check only what affects the split. Compare existing issues (including closed ones), branches, PRs and cards with the desired behavior. Preserve existing issue identity when revising a plan. Never overwrite work in progress from a newer spec without reconciling its scope first.

### 3. Draft vertical slices

Break the work into **tracer bullet** tickets.

<vertical-slice-rules>

- Each slice cuts a narrow but COMPLETE path through every relevant layer (schema, API, UI, tests): vertical, NOT a horizontal slice of one layer
- A completed slice is demoable or verifiable on its own
- Each slice is sized to fit in a single fresh context window
- Any required prefactoring should be done first, with its own proof that behavior is preserved

</vertical-slice-rules>

Give each ticket its **blocking edges**: the other tickets that must complete before it can start. A ticket with no blockers is a candidate for admission, not authorization to run.

**Wide refactors are the exception to vertical slicing.** A **wide refactor** is one mechanical change (rename a column, retype a shared symbol) whose **blast radius** fans across the whole codebase, so a single edit breaks thousands of call sites at once and no vertical slice can land green. Don't force it into a tracer bullet; sequence it as **expand–contract**. First expand: add the new form beside the old so nothing breaks. Then migrate the call sites over in batches sized by blast radius (per package, per directory), each batch its own ticket blocked by the expand, keeping CI green batch to batch because the old form still exists. Finally contract: delete the old form once no caller remains, in a ticket blocked by every migrate batch. If no batch can land green independently, revisit the boundary with the Architect. Do not invent a shared integration branch or waive checks.

### 4. Validate the plan without an extra approval round

For each candidate record title, what it delivers, acceptance IDs, true blockers, shared surfaces and a demonstration. Test the split:

- Would the result be useful or verifiable in isolation on `dev`? If not, combine it with its consumer or design a compatible intermediate state.
- If A landed tomorrow instead, could B still be implemented and tested today? If yes, do not impose an A → B dependency. Record a scheduling conflict separately if both touch a fragile shared contract.
- Is every in-scope acceptance criterion accounted for? Assign a primary owner; list cross-feature regression checks explicitly. Identify any missing or unsourced behavior. No cycles, unresolved dependency identifiers or unapproved additions.
- Can a new Coder session start from the issue and the referenced versioned documents? If not, improve the brief. If the task is too broad, split by behavior rather than by layer.

Resolve granularity and ordering yourself. Auto/Full determines the Architect's interview style, not the Orchestrator's autonomy. A changed product goal goes to the person; an invalid technical premise goes to the Architect. Hold only the affected scope. Do not ask the user to confirm routine batches.

### 5. Publish only authorized GitHub issues

Before publishing, load `skill_view(name="cf-flow", file_path="references/intake.md")` for duplicate prevention and read-back. Use the adapted [agent brief](references/AGENT-BRIEF.md) via `skill_view(name="to-tickets", file_path="references/AGENT-BRIEF.md")` to write the issue body. The body is the operational brief; do not also post an identical comment. Do not duplicate the original spec.

Publish in dependency order, using actual issue URLs for blockers. Prefer native dependencies when available; otherwise keep explicit links in the issue. If there is a parent product issue, link it without closing or repurposing it. Do not set automatic dispatch labels. Creating an issue never grants permission to start a worker.

### 6. Handoff to `cf-flow`

Return the approved revision, durable feature IDs, verified issue URLs, blockers and reasons, scheduling conflicts, uncovered criteria and the next eligible set. Record sequencing in the project's existing roadmap, if authorized. It is not a second board. If publication stopped midway, leave the verified subset and the remaining IDs so a fresh session can continue without duplicates. Do not dispatch from this skill.
