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

#### 3.5. Draft shared contracts

A decision that spans more than one slice cannot belong to a single slice. Version it in `contracts.md` alongside the spec. Every slice that touches the contract must use it and cite its ID, never redefine it. Start from [templates/contracts.md](templates/contracts.md):

```markdown
# Contratti — <progetto>

## C-<NOME>
<Una sola frase normativa che tutte le issue devono rispettare.>
Nessuna issue ridefinisce questo contratto. Chi lo tocca lo cita per ID.
```

Examples, not requirements: a shared data schema (common fields, versioning, soft delete), a save/concurrency protocol (409, diff, reapply), a refresh protocol (polling, interval, focus, dirty forms), access and sessions, cross-cutting permissions, or the stack and architectural boundaries.

A feature, acceptance criterion or task is not a contract. If it has an acceptance criterion of its own, it belongs in an issue. Admit a contract only if it rules out alternative solutions to the shared decision: if two compliant issues could implement that point differently, it is not yet a contract.

If the spec leaves a cross-slice decision open, ask the Architect one question before writing the issues. Do not open an issue for the question or decide it yourself.

### 4. Validate the plan without an extra approval round

For each candidate record title, what it delivers, acceptance IDs, true blockers, shared surfaces and a demonstration. Test the split:

- Would the result be useful or verifiable in isolation on `dev`? If not, combine it with its consumer or design a compatible intermediate state.
- If A landed tomorrow instead, could B still be implemented and tested today? If yes, do not impose an A → B dependency. Record a scheduling conflict separately if both touch a fragile shared contract.
- Is every in-scope acceptance criterion accounted for? Assign a primary owner; list cross-feature regression checks explicitly. Identify any missing or unsourced behavior. No cycles, unresolved dependency identifiers or unapproved additions.
- Can a new Coder session start from the issue and the referenced versioned documents? If not, improve the brief. If the task is too broad, split by behavior rather than by layer.

Resolve granularity and ordering yourself. Auto/Full determines the Architect's interview style, not the Orchestrator's autonomy. A changed product goal goes to the person; an invalid technical premise goes to the Architect. Hold only the affected scope. Do not ask the user to confirm routine batches.

#### 4.5. Cut review

This section is a filter applied before §4 during execution.
§4.5 runs before publishing; §4 runs during implementation.
When both could apply, §4.5 wins. In particular:
- a 'scheduling conflict over a shared fragile contract' (§4)
  is superseded by writing the contract in §3.5;
- an 'intermediate compatible state' (§4) is allowed only if
  the interface it relies on is itself a contract in §3.5.

Before publishing issues, write the cut review in `cut.md` alongside the spec, using [templates/cut.md](templates/cut.md). This is the Orchestrator's self-check, not client approval. If the review finds **any rework (> 0)**, do not publish or hand off the plan. Return to §3 and redo the split. If the spec cannot be split vertically, return it to the Architect.

Rework means that slice N cannot be implemented without modifying code created by slice M. Merely depending on M is normal. If N has to change M's code, the split is horizontal even if it looks vertical.

```markdown
# Cut review — <progetto>

## Forward-dependency
Per ogni coppia (M, N) con M < N:
«Implementare N richiede di modificare codice creato in M?» Sì/No.
Se sì, fondi N con M oppure fai assorbire a M il contratto che N avrebbe ridefinito.
In entrambi i casi N sparisce come issue separata.
Rework atteso: X/N. Se > 0, il taglio è sbagliato.

## Cardinalità
Numero di issue: K.
- Se K > 7: stai tagliando per strati o per settimane? Rifai il taglio.
- Se K = 1: dichiara esplicitamente «il progetto è una sessione».

## Fusioni
<Coppie fuse e motivo di ogni fusione.>

## Issue risultanti
1. <Frase che un utente capisce>
2. ...
```

### 5. Publish only authorized GitHub issues

Before publishing, load `skill_view(name="cf-flow", file_path="references/intake.md")` for duplicate prevention and read-back. Use the adapted [agent brief](references/AGENT-BRIEF.md) via `skill_view(name="to-tickets", file_path="references/AGENT-BRIEF.md")` to write the issue body. The body is the operational brief; do not also post an identical comment. Do not duplicate the original spec.

Publish in dependency order, using actual issue URLs for blockers. Prefer native dependencies when available; otherwise keep explicit links in the issue. If there is a parent product issue, link it without closing or repurposing it. Do not set automatic dispatch labels. Creating an issue never grants permission to start a worker.

### 6. Handoff to `cf-flow`

Return the approved revision, durable feature IDs, verified issue URLs, blockers and reasons, scheduling conflicts, uncovered criteria and the next eligible set. Record sequencing in the project's existing roadmap, if authorized. It is not a second board. If publication stopped midway, leave the verified subset and the remaining IDs so a fresh session can continue without duplicates. Do not dispatch from this skill.
