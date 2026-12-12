# Test-Driven Development

Adapted from `mattpocock/skills`, `skills/engineering/tdd`, revision `8497ce434abe59d36dc159ef47d46b4f84912c4f`. MIT; see the enclosing LICENSE.

TDD is the red → green loop. This skill is the reference that makes that loop produce tests worth keeping: what a good test is, where tests go, the anti-patterns, and the rules of the loop. Every section applies on every cycle: consult them before and during the loop, not after.

When exploring the codebase, read `GLOSSARY.md` (if it exists) so test names and interface vocabulary match the project's domain language, and respect ADRs in the area you're touching.

## What a good test is

Tests verify behavior through public interfaces, not implementation details. Code can change entirely; tests shouldn't. A good test reads like a specification: "user can checkout with valid cart" tells you exactly what capability exists, and it survives refactors because it doesn't care about internal structure.

For examples or decisions about doubles read [tests.md](tests.md) or [mocking.md](mocking.md) via `skill_view(name="cf-feature", file_path="references/tests.md")` or `references/mocking.md` only as needed.

## Seams: where tests go

A **seam** is the public boundary you test at: the interface where you observe behavior without reaching inside. Tests live at seams, never against internals.

Use the public boundaries and acceptance criteria approved in the spec and issue. Otherwise choose the nearest existing observable contract. Do not request a technical sign-off from the user. If the contract itself must change, return that decision to the Orchestrator before coding. No additional design or review skill is required.

## Anti-patterns

- **Implementation-coupled**: mocks internal collaborators, tests private methods, or verifies through a side channel (querying the database instead of using the interface). The tell: the test breaks when you refactor but behavior hasn't changed.
- **Tautological**: the assertion recomputes the expected value the way the code does (`expect(add(a, b)).toBe(a + b)`, a snapshot derived by hand the same way, a constant asserted equal to itself), so it passes by construction and can never disagree with the code. Expected values must come from an independent source of truth: a known-good literal, a worked example, the spec.
- **Mock drift**: a boundary mock returns, raises or writes something the real dependency never would, so the test passes against behaviour that doesn't exist. Take the mock's behaviour from an independent source of truth too: a recorded response, the dependency's docs or types, a contract test.
- **Horizontal slicing**: writing all tests first, then all implementation. Bulk tests verify _imagined_ behavior: you test the _shape_ of things rather than user-facing behavior, the tests go insensitive to real changes, and you commit to test structure before understanding the implementation. Work in **vertical slices** instead: one test → one implementation → repeat, each test a **tracer bullet** that responds to what the last cycle taught you.

## Rules of the loop

- **Red before green.** Write the failing test first, then only enough code to pass it. Don't anticipate future tests or add speculative features.
- **One slice at a time.** One seam, one test, one minimal implementation per cycle.
- **Verify the red.** Run it before the patch. A broken environment, unrelated exception or a test that already passes is not evidence for the defect. Confirm the observed failure matches the missing behavior.
- **Clean up after green.** Unlike the upstream workflow, the Coder owns local cleanup before requesting independent review. Remove any temporary scaffolding, duplicated rules, hardcoded test answers and unused code. Improve names. Re-run the targeted test and the project regression checks on the final state. Do not broaden scope.
- **Evidence.** Report the test name and the meaningful difference before/after, not a pasted log. For a pure refactor preserve existing behavior with a passing baseline; do not make a test fail artificially.
