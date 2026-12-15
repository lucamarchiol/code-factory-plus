---
name: grilling
description: "Progetta per decisioni dipendenti in modalità Auto o Full."
license: MIT
metadata:
  hermes:
    tags: [software-architect]
---

<!-- Adapted from mattpocock/skills@8497ce434abe59d36dc159ef47d46b4f84912c4f / skills/productivity/grilling/SKILL.md. Copyright (c) 2026 Matt Pocock. MIT; see LICENSE. -->

# Design interview · Auto / Full

A direct request to design a tool is a design mandate, not approval of implementation. Reuse any flow, rules, examples and exclusions from `shape-tool` or the user's brief. Resolve only gaps or contradictions; never repeat the intake. Respond in the user's language. With Hermes, load `skill_view(name="grilling", file_path="references/decision-policy.md")` and `skill_view(name="domain-modeling")` before the first design round. For stack selection or reuse read `references/technology-stacks.md` through this skill. If a necessary reference is unavailable, state the gap rather than silently switching modes.

Stress-test the plan until the consequential decisions are resolved. Map this as a **design tree**: every decision branches into the decisions that hang off it.

**Missing answers are not consent.** For `clarify`, check `outcome` and every response. On timeout, cancellation, delivery failure or partial answers, preserve explicit choices, identify the unanswered items in ordinary chat and ask for a written reply. Mark recommendations as proposals, not decisions. End the turn there: do not call `save_design`, request approval or advance to `to-spec`. Resume only after the person answers the open questions or explicitly delegates them. A product answer is never approval of a revision.

Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Classify each item as fact, delegated technical choice, or human decision. In **Auto** (default), resolve technical choices within mandate yourself, recording rationale and implications in the draft. Never answer a human decision on the user's behalf. In **Full**, include the open technical choices in the human set. For either mode, ask the whole human subset in one round: number each question and give your recommended answer. Wait on those branches. If the subset is empty, do not manufacture a question; advance the tree.

Format a round like so:

```
❓ **Q1** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>

---

❓ **Q2** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>
```

Word each question so "yes" accepts your recommended answer.

Each round of decisions reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. Recompute the frontier and ask the next round. A question whose answer depends on another question still open in this round belongs to a _later_ round, not this one.

Finding _facts_ is your job. Use the smallest relevant evidence; prefer a manifest or configuration over reading an entire codebase. Do not start a separate research agent by default. When evidence cannot be obtained, record the uncertainty and which recommendation it could overturn.

Save concrete examples, non-goals, constraints and acceptance criteria in the authorized draft as they emerge. The glossary and ADRs alone are not a specification. For multi-session design only, load `references/wayfinder.md` via `skill_view` on `grilling`. No map is needed for an ordinary session.

Finish when every in-scope branch is settled or explicitly blocked. A missing business decision stays open; a delegated design choice is not a request for user confirmation. Load `skill_view(name="to-spec")` immediately to formalize the result in this session. No separate user command is needed. For blocked work, mark the draft as such. Always obtain explicit approval of the resulting revision before production handoff.
