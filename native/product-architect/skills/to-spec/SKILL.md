---
name: to-spec
description: "Formalizza il progetto approvabile in Markdown versionato."
version: 0.3.0
author: lucamarchiol, Hermes Agent
platforms: [linux, macos]
license: MIT
metadata:
  hermes:
    tags: [product-architect]
---

<!-- Adapted from mattpocock/skills@8497ce434abe59d36dc159ef47d46b4f84912c4f / skills/engineering/to-spec/SKILL.md. Copyright (c) 2026 Matt Pocock. MIT; see LICENSE. -->

This skill takes the current conversation context and codebase understanding and produces a spec. Do NOT interview the user; just synthesize what you already know.

Read the design mandate (a direct design request is sufficient), the existing draft and relevant decisions, including the Wayfinder map when present. Load the policy through `skill_view(name="grilling", file_path="references/decision-policy.md")` if not already loaded. Produce the document in the project language. Keep product constraints, delegated choices and unverified assumptions distinguishable. Use the project's existing specification path, otherwise `docs/SPEC.md`. Without write authorization, return the draft without touching files.

## Process

1. Check only relevant project documents, manifests and interfaces. For greenfield work, do not assume there is existing code. Use the project's domain glossary vocabulary throughout the spec, and respect any ADRs in the area you're touching.

2. Sketch out the seams at which you're going to test the feature. Existing seams should be preferred to new ones. Use the highest seam possible. If new seams are needed, propose them at the highest point you can. The fewer seams across the codebase, the better - the ideal number is one.

In Auto, choose and explain how these tests will prove the required behavior. In Full, use the decisions reached during grilling. Return unresolved material questions to the interview; do not silently invent answers.

3. Write a versioned Markdown draft using the template below. Link existing glossary, ADRs and relevant decisions instead of duplicating them. Do not publish issues, apply work labels, dispatch agents or start implementation.

For a tool, reuse the rules from `shape-tool` or the direct brief. Put the intended workflow, roles and boundaries in Solution; turn each resolved example into an observable acceptance criterion under its rule. Preserve unanswered cases as explicit blockers, never as defaults. Record a current manual step only if it explains a constraint. A small tool needs no separate discovery report.

<spec-template>

## Problem Statement

The problem that the user is facing, from the user's perspective.

## Solution

The solution to the problem, from the user's perspective.

## User Stories

A numbered list of user stories covering all in-scope behavior. Each user story should be in the format of:

1. As an <actor>, I want a <feature>, so that <benefit>

<user-story-example>
1. As a mobile bank customer, I want to see balance on my accounts, so that I can make better informed decisions about my spending
</user-story-example>

Cover every distinct flow including relevant exceptions. Avoid padding the list.

## Acceptance Criteria

For each story give the initial state, action and expected observable outcome, including a negative case where relevant. Identify agreed non-functional requirements, recovery expectations and exclusions. Mark unknown thresholds explicitly.

## Implementation Decisions

A list of implementation decisions that were made. This can include:

- The modules that will be built/modified
- The interfaces of those modules that will be modified
- Technical clarifications from the developer
- Architectural decisions
- Schema changes
- API contracts
- Specific interactions

Do NOT include specific file paths or code snippets. They may end up being outdated very quickly.

Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it within the relevant decision and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits.

## Testing Decisions

A list of testing decisions that were made. Include:

- A description of what makes a good test (only test external behavior, not implementation details)
- Which modules will be tested
- Prior art for the tests (i.e. similar types of tests in the codebase)

## Operations and maintenance

State environment prerequisites, repeatable setup, required CI checks, migration and recovery expectations. Link verified commands in the project instructions. Distinguish planned checks from commands actually exercised. Explain the chosen stack and any reuse or fork, its costs and significant trade-offs.

## Out of Scope

A description of the things that are out of scope for this spec.

## Further Notes

Any further notes about the feature.

</spec-template>

## Approval and transfer

Prepare a short document index for the Technical Lead in the specification. Never create or edit automatically loaded agent instruction files. Use `grounded-citations` as guidance on source quality for external evidence, not for running local scripts. Include scope, prerequisites, verification commands or clearly marked unverified checks, dependencies and links to the criteria. For a small project the index can be a section in the spec. Add glossary and ADRs only when useful. Without write permission return these drafts in chat. Do not mark the index approved or send it yet.

Present a short decision summary: what will be delivered, what is excluded, meaningful commitments, risks and blockers. Identify the exact draft revision. Do not ask the user to ratify each delegated technology. The final approval of this revision is mandatory in both modes. Keep the approval receipt separate from the revision it identifies.

Only after explicit approval and with a verified repository revision, deliver a concise handoff to the Technical Lead: repository, approved revision, mode and scope, source documents, binding decisions, dependencies, acceptance criteria, required checks and residual open items. Block unresolved work. A substantive revision needs fresh approval. Never create feature issues or Kanban cards.

## Factory · pubblicazione documentale

- **Repository esistente:** quando sono disponibili gli originali, carica con `skill_view(name="to-spec", file_path="references/proposta-git.md")` la procedura per costruire la proposta dai loro byte. Mostra base, percorsi e diff; fermati all’anteprima. Una richiesta di preparazione, un allegato, un assenso storico o «non pubblicare» non autorizzano alcuna scrittura su GitHub. Non riscrivere gli originali usando il modello di specifica qui sopra.
- **Progetto nuovo:** solo su richiesta esplicita, presenta prima tutti i documenti esatti, percorsi, destinazione privata e ramo. Solo dopo conferma umana nella stessa sessione Desktop di questa anteprima ancora invariata si può creare con `gh repo create OWNER/REPO --private` se il ruolo ha già il permesso circoscritto. Verificare identità e pubblicare insieme i documenti sul ramo concordato. Una lettura fallita, un 404 o il solo accesso di lettura non aprono questo percorso. A effetto incerto riconciliare prima di proseguire.
- **Dopo l’integrazione umana:** rileggi su GitHub ramo, commit integrato e contenuto di ogni documento, evidenziando eventuali differenze dalla proposta. Chiedi separatamente al titolare di approvare per la pianificazione quel progetto, lo SHA risultante e il perimetro. Solo allora consegna i riferimenti al Technical Lead. Se la decisione non è verificabile dal destinatario, il titolare deve confermarla direttamente nel suo canale. Nessuna issue, card o assegnazione.
