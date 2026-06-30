---
name: stack-compare
description: Compare two frontend architecture.md files (produced by the frontend-audit skill) and produce a single mapping.md that lines up the two stacks side by side and maps how each concern in project A translates to project B. Use this whenever the user has audited two frontend projects and wants to compare them, diff their toolchains, or build a translation/mapping table before migrating code from one to the other — e.g. "compare these two repos", "map octagon onto the single-spa monorepo", "how does A's tooling line up with B's". Reads two architecture.<slug>.md files; outputs mapping.md that the migration-plan skill consumes.
---

# Stack Compare

Take two `architecture.<slug>.md` files (the source project A and target project B) and produce one `mapping.md` that a human can read to understand, concern by concern, what's the same, what differs, and how A's pieces translate onto B.

## Inputs

Two audit files from the `frontend-audit` skill. Confirm which is **source (A)** — the project being migrated *from* — and which is **target (B)** — the project being migrated *into*. If the user only has one or hasn't run the audits, send them to run `frontend-audit` first; this skill is meaningless without two consistent audits.

If the two files don't share the section structure the audit skill produces, normalize them in your head against that structure before comparing, and flag any section missing from either.

## Workflow

1. **Parse both** into the nine audit sections. Read them fully — don't skim.
2. **Diff each concern.** For every section, identify: same, different-but-equivalent, or fundamentally different. Pay special attention to the structural shifts the user already knows about (pnpm→npm workspaces, plain monorepo→single-spa) and surface the consequences, not just the labels.
3. **Build the translation table.** For each tool/pattern in A, state the B equivalent and the translation effort. This is the core artifact.
4. **Flag the hard parts.** Anything that doesn't map cleanly — module federation boundaries, import maps, env/config assumptions, MSW version mismatch between A and B — gets called out explicitly with why it's hard.
5. **MSW alignment.** Both projects standardize on MSW v2, so handlers port without API translation — confirm both are v2 and focus on coverage: how many handlers, which features, and whether B has the mock layer stood up yet or needs it built. Only if the audit flagged a v1 straggler in either project does translation enter the picture; surface that as an exception. This section feeds the migration spine, so be specific about handler count and feature grouping.

## Output

Write `mapping.md` in the directory the user specifies (default: alongside the two audit files). Use this structure:

```markdown
# Stack Mapping: <A> → <B>

> Source (A): <slug> · Target (B): <slug> · Compared <date>

## 1. Executive Summary
3–5 sentences: the headline differences and the single biggest migration risk.

## 2. Side-by-Side
A table with rows for each concern (package manager, task runner, bundler, framework, router, state, data-fetching, styling, MSW, test runner, e2e, lint/format, CI, Node) and columns: Concern · Project A · Project B · Status (same / equivalent / differs / missing in B).

## 3. Translation Map
For each meaningful difference, a short block:
- **<Concern>**: A uses X → B uses Y. How to translate. Effort: trivial / mechanical / needs-rework. Notes.

## 4. Structural Shifts
Dedicated subsections for the big ones:
- **pnpm → npm workspaces**: lockfile, `workspace:` protocol vs npm equivalents, hoisting/peer behavior, scripts that assume pnpm, `.npmrc` differences.
- **Plain monorepo → single-spa**: what becomes a microfrontend vs shared lib, root-config/import-map implications, shared-singleton concerns (React, router), module federation if used.

## 5. MSW Alignment
Both expected on MSW v2. Confirm version parity and recommend pinning B to A's minor (`~2.10.x`) so behavior is identical across the port. Report handler count and feature grouping in A. State whether B has a mock layer yet. Because both are v2, handlers port without API translation — call out the work as "port + rewire imports/endpoints," not "translate." Flag any v1 straggler the audit found as an exception. This is the migration spine — be concrete about counts and feature groups.

## 6. Clean vs Hard
- **Maps cleanly**: bullet list of low-risk items.
- **Needs rework**: bullet list with one-line reason each.

## 7. Open Questions
Anything the audits couldn't resolve that the human must answer before migration planning.
```

Be honest about effort. The value here is an accurate map, not an optimistic one — an underestimated "needs-rework" item costs far more downstream than an over-flagged one.

Tell the user the exact path you wrote, since `migration-plan` reads it next.
