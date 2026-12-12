# Wayfinder · design across sessions

Adapted from Matt Pocock’s `wayfinder` (MIT, see the enclosing skill’s LICENSE). This reference is part of `grilling`, not a second scheduler or GitHub tracker. Only use when a single design session cannot hold the effort. Work within the approved software mandate; the destination is a specification or design decision, not an implementation. The active Auto/Full decision policy still applies.

## Plan, don't do

Wayfinder is **planning** by default: each ticket resolves a decision, and the map is done when the way is clear, with nothing left to decide before someone goes and does the thing. The pull to just do the work is usually the signal you've reached the edge of the map and it's time to hand off. Do not execute tasks, launch research workers or create external issues from this map.

## Refer by name

Use descriptive titles as links to the relevant decision files, not a string of opaque identifiers. Retain the stable identifiers in the files.

## The Map

Use one Markdown index in the authorized project area (`docs/design/MAP.md` by default), with decision files in `docs/design/decisions/`. Do not create a second index if there is an existing convention. Without a writable design area, propose the map in conversation and say it is not persisted.

The map is an **index**, not a store. It lists the decisions made and points at the tickets that hold their detail; a decision lives in exactly one place, its ticket, so the map never restates it, only gists it and links.

### The map body

The whole map at low resolution, loaded once per session. Open tickets are **not** listed: find them from the decision files’ status and dependencies.

```markdown
## Destination

<what reaching the end of this map looks like: the spec, decision, or change this effort is finding its way to. One or two lines; every session orients to it before choosing a ticket.>

## Notes

<domain; skills every session should consult; standing preferences for this effort>

## Decisions so far

<!-- the index: one line per closed ticket, enough to judge relevance, then zoom the link for the detail the ticket holds -->

- [<closed ticket title>](link): <one-line gist of the answer>

## Not yet specified

<!-- see "Fog of war": in-scope fog you can't ticket yet; graduates as the frontier advances -->

## Out of scope

<!-- see "Out of scope": work ruled beyond the destination; closed, never graduates -->
```

### Tickets

Each decision has a stable filename and a small record. It is not a feature issue. One writer per map; read again before edits. Suspend if concurrent edits conflict. Do not treat a stale session as the owner.

```markdown
# <name>
Status: open | waiting | resolved | excluded
Owner: architect | person
Kind: evidence | design | interview | prerequisite
Depends on: <relative links or none>
## Question
<one concrete question>
## Resolution
<decision, who made it, evidence and consequences; link to an ADR when relevant>
```

The frontier is the set of open questions whose dependencies are resolved. If no item is ready, check for cycles, excluded dependencies and waiting decisions rather than declaring the map complete.

## Ticket Types

- **Evidence:** look up a fact from a limited, pertinent source. Save a reference and its effect on the decision. No automatic subagents or external actions.
- **Design:** in Auto resolve delegated choices with evidence; in Full move open technical choices to interview. Do not label an Architect decision as a human approval.
- **Interview:** use `grilling` and `domain-modeling` for decisions requiring a human. Never simulate their answer. If waiting, persist the exact question and continue independent analysis.
- **Prerequisite:** describe missing access, an experiment or a prototype and why it matters. Record a blocker until separately authorized and resolved. Do not create a service, provision access or write application code.

## Fog of war

The map is _deliberately_ incomplete: don't chart what you can't yet see. Beyond the live tickets lies the **fog of war**: the dim view of decisions and investigations you can tell are coming but can't yet pin down, because they hang on questions still open. Resolving a ticket clears the fog ahead of it, graduating whatever's now specifiable into fresh tickets, one at a time, until the way to the destination is clear and no tickets remain.

The map's **Not yet specified** section is where that dim view is written down: the suspected question, the area to revisit later. It's the undiscovered frontier _toward_ the destination: everything here is in scope, just not sharp enough to ticket. Write as loosely or as fully as the view allows; it doubles as a signpost for collaborators reading where the effort is headed.

**Fog or ticket?** The test is whether you can state the question precisely now, _not_ whether you can answer it now.

- **Ticket when** the question is already sharp, even if it's blocked and you can't act on it yet.
- **Not yet specified when** you can't yet phrase it that sharply. Don't pre-slice the fog into ticket-sized pieces: it's coarser than a ticket, and one patch may graduate into several tickets, or none, once the frontier reaches it.

**Not yet specified** excludes what's already decided (Decisions so far), what's already a live ticket, and what's out of scope (the next section).

## Out of scope

Fog only ever gathers _toward_ the destination. The destination fixes the scope, so work beyond it is **out of scope**: it isn't fog, and it doesn't belong in **Not yet specified**. It gets its own **Out of scope** section on the map: work you've consciously ruled out of _this_ effort. Scope, not sharpness, lands it here.

Out-of-scope work never graduates (the frontier stops at the destination), so it returns only if the destination is redrawn, and then as a fresh effort, not a resumption.

Ruling something out of scope is a scoping act, not a step on the route. When a ticket that already exists turns out to sit past the destination (mis-scoped in while charting, or exposed by a resolution), **close it** (a closed ticket is unambiguously off the frontier) and leave one line in the **Out of scope** section: the gist plus why it's out of scope, linking the closed ticket. It stays out of **Decisions so far**, which records the route actually walked; a scope boundary isn't a step on it.

## Invocation

### Chart the map

1. Name the destination from the mandate, using `grilling` and `domain-modeling` for actual ambiguities. If the work fits in one session, skip the map.
2. Survey the whole decision tree breadth-first before going deep. Separate vague in-scope areas from excluded work.
3. Set destination, active mode, fixed constraints and references in the map. Give each precise question its own file. Link dependencies in a second pass, once identifiers exist.

### Work through the map

1. Read the index and the current frontier. If the user names a pending question, establish its prerequisites. Otherwise select the decision that unlocks the most work. Read only related decision records.
2. Resolve one coherent decision at a time using its type and active policy. A session boundary must never require the user to answer a technical choice delegated in Auto.
3. Persist the evidence and resolution in the record. Update the index with a named link and a one-line summary. If something is now out of scope, mark it excluded and record why. Supersede invalidated decisions explicitly, preserving history.
4. Graduate newly precise questions from the fog. Update the draft spec and relevant glossary or ADR. Record the next unresolved point before interrupting. Never infer approval from a closed map.
5. Once the destination is reached, load `to-spec`. If human decisions are outstanding, hand back just those questions, not the whole map.
