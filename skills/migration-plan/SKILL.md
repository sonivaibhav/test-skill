---
name: migration-plan
description: Turn a mapping.md (from the stack-compare skill) into a concrete, step-by-step migration playbook for moving a frontend project A into a new target project B, using an MSW-mocks-first strategy — stand B up as a fully running app backed entirely by mock data, then incrementally swap mocks for real API calls. Use this whenever the user wants a migration plan, a phased cutover, an incremental rewrite plan, or an MSW-first stand-up of a new frontend — e.g. "plan the migration from octagon to the single-spa monorepo", "how do we stand up B on mocks first", "give me a step-by-step cutover". Produces migration-playbook.md. Favors small reversible steps over big-bang changes; also advises on repo/git-history strategy.
---

# Migration Plan

Produce `migration-playbook.md`: an ordered, small-step plan to migrate project A into project B, where B is first stood up as a fully running application backed entirely by MSW mocks (a "static site with real UI, fake data"), then mocks are swapped for real API calls one slice at a time.

The governing principle is **small, reversible steps over big-bang changes.** Every phase should leave B in a runnable, demoable state. If a step can't be made reversible or independently shippable, split it.

## Inputs

The `mapping.md` from `stack-compare` (which itself rests on two `architecture.md` files). If it's missing, route the user back through `frontend-audit` → `stack-compare`. Also confirm with the user:
- Confirm both projects are on MSW v2 (expected) — handlers port without API translation, only import-path and endpoint rewiring. **Pin B to the same minor as A, `msw@~2.10.x` (A is on 2.10.2), so handler behavior is byte-identical across the move; bump later as a deliberate, separate step if desired.** If stack-compare flagged a v1 straggler, plan a one-off translation for those handlers as an exception.
- Whether B already exists or is being created now (drives the repo-strategy section).

## Repo & git-history strategy (advise before planning steps)

The user wants to preserve A's git history but B is a *new single-spa monorepo* with a different package manager and shell architecture. A straight fork inherits A's entire root structure, which fights the clean single-spa setup. Present these options and recommend based on their priorities (clean target + simple start):

1. **Fresh B + `git subtree` import of A's packages** *(recommended default)*. Initialize B clean as a single-spa npm-workspace monorepo, then `git subtree add` the specific A packages worth carrying, preserving their history without importing A's root toolchain. Clean target, history retained where it matters.
2. **`git filter-repo` to extract** chosen packages from A with full history, then add them as subtrees/remotes into fresh B. More control, slightly more setup.
3. **Fork A → B, then gut and rebuild.** Simplest to start; history fully preserved in the object graph; but early commits are messy and you spend day one deleting A's root architecture.

State the trade-offs in the playbook and let the user pick. Don't silently assume.

## The MSW-first spine

This is the backbone of the plan. Sequence:

1. **Scaffold B's shell** — single-spa root-config, import map / module federation, shared singletons (React, router), build tooling on B's stack (npm workspaces). B renders an empty but running shell.
2. **Stand up the mock layer in B first** — bring MSW v2 into B, wire the browser worker, gate it behind an env flag so the same build can run mocked or live. Port A's v2 handlers (import-path and endpoint rewiring only — no API translation, since both are v2) so B has mock data for the features you're about to move.
3. **Port UI feature-by-feature against mocks** — move each feature/microfrontend from A into B, pointed at MSW. After each feature, B is a fuller running app on fake data. No real backend needed yet. This is where "B works as a static demo site" becomes true.
4. **Swap mocks for real APIs, one handler at a time** — once a feature's UI is stable in B on mocks, replace its MSW handler(s) with real API calls (remove/disable the handler, point the data layer at the real endpoint, verify, ship). Because everything is behind the env flag and one handler at a time, each swap is small and reversible — if the real endpoint misbehaves, flip back to the mock.
5. **Decommission** — once all handlers for a domain are swapped, remove those mocks; keep MSW around for tests and local dev.

Order features by: lowest dependency/coupling first, then highest demo value. Shared design-system/libs that many features need come before the features that consume them.

## Output

Write `migration-playbook.md`. Structure:

```markdown
# Migration Playbook: <A> → <B>

> Strategy: MSW-mocks-first, incremental cutover · Generated <date>

## 1. Goal & Principles
The end state, and the rules: every step leaves B runnable; small reversible steps; mocks behind an env flag; one handler swapped at a time.

## 2. Repo & Git-History Strategy
The chosen approach (from the 3 options) with the exact initial commands, and why.

## 3. Phase 0 — Stand up B's shell
Concrete steps to get an empty running single-spa shell on npm workspaces: root-config, import map / module federation, shared singletons, build/lint/test baseline. Definition of done: shell runs and serves an empty app.

## 4. Phase 1 — Mock layer in B
Steps to bring MSW v2 into B pinned to `~2.10.x` (matching A's 2.10.2 — pin it in B's package.json and lockfile before porting any handlers), wire the browser worker, add the env flag (e.g. VITE_USE_MOCKS), and port the first batch of v2 handlers (import/endpoint rewiring only). DoD: B runs fully on mock data.

## 5. Phase 2 — Port UI feature-by-feature (on mocks)
An ordered feature list (dependency-light first, then demo value). For each: what moves, which handlers back it, DoD. Each row is independently shippable and leaves B demoable.

## 6. Phase 3 — Swap mocks → real APIs
The per-handler cutover loop, written as a repeatable checklist:
1. Pick one handler/endpoint. 2. Point its data layer at the real API. 3. Disable/remove that handler (or flip the env flag for it). 4. Verify against real backend. 5. Ship. 6. On failure, revert to mock.
List the endpoints in suggested swap order.

## 7. Phase 4 — Decommission & harden
Remove migrated mocks, keep MSW for tests/dev, final cleanup, remove A dependencies.

## 8. Per-Step Checklist Template
A reusable block the user copies for each unit of work: branch, change, run B mocked, run tests, demo, ship, rollback note.

## 9. Risks & Rollbacks
The hard items from mapping.md, each with its rollback. Emphasize that the env flag + one-handler-at-a-time design is what makes rollback cheap.
```

Keep every step small enough to do in one sitting and ship behind the mock flag. When in doubt, split a step rather than batching changes — the whole value of this plan is that B never stops running and nothing is irreversible.

Tell the user the path you wrote and suggest they start at Phase 0.
