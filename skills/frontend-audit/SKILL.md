---
name: frontend-audit
description: Audit a frontend project (or one workspace package) and produce a single architecture.md reference file capturing folder structure, package manager, build tooling, frameworks, MSW setup and version, testing stack, and all other frontend tooling. Use this whenever the user wants to document, inventory, map out, or "audit" a frontend codebase's architecture and toolchain — especially before a migration, comparison, or onboarding. Trigger on phrases like "audit this repo", "document the architecture", "what's the stack", "inventory the tooling", or when running the same analysis across two projects to compare them. Run once per project. Its output feeds the stack-compare and migration-plan skills.
---

# Frontend Audit

Produce an accurate, evidence-based `architecture.md` for one frontend project by reading config files, scanning the folder tree, and running inspection commands. Do not guess — every claim in the output must trace back to a file or command output you actually observed.

## When this runs against a monorepo

A monorepo has a root toolchain plus per-package toolchains. Capture both:
- **Root level**: workspace manager, task runner, shared build/lint/test config, CI.
- **Per package**: framework, bundler, test setup, MSW usage, local deviations from root.

If the user points you at one specific package, audit that package but still note the root workspace context (manager, task runner) so the output is self-contained.

## Workflow

Do these in order. Each step gathers evidence; the report is written last from that evidence.

### 1. Identify the root and workspace manager

Read the root `package.json`. Determine the package manager from lockfile and config:
- `pnpm-lock.yaml` + `pnpm-workspace.yaml` → pnpm workspaces
- `package-lock.json` + `workspaces` field → npm workspaces
- `yarn.lock` → yarn (check `.yarnrc.yml` for berry vs classic)
- Presence of `nx.json`, `turbo.json`, `lerna.json` → Nx / Turborepo / Lerna task layer on top

Record exact versions where pinned (`packageManager` field, engines).

### 2. Enumerate workspace packages

From the workspace globs (`pnpm-workspace.yaml` packages list, or root `workspaces` array), list every package. For each, note its path, `name`, and whether it's an app, a library, or config/tooling. Use the command reference in `references/audit-commands.md` for the exact commands per package manager.

### 3. Detect build & bundler tooling

For the root and each app package, look for and read the relevant config:
- `vite.config.*`, `webpack.config.*`, `rspack.config.*`, `rollup.config.*`, `esbuild`, `tsup`, `parcel`
- `tsconfig.json` chain (extends, references — important in monorepos)
- For single-spa specifically: `single-spa` deps, `import-map`, `root-config`, `@single-spa/*`, module federation (`ModuleFederationPlugin`)

Record the bundler, its version, and any notable config (aliases, externals, module federation remotes/exposes).

### 4. Detect frameworks & core libs

From dependencies: React/Vue/Angular/Svelte (+ version), router, state management (Redux/Zustand/Jotai/MobX/Pinia), data fetching (React Query/SWR/Apollo/RTK Query), styling (Tailwind/styled-components/emotion/CSS modules/Sass), component libraries.

### 5. MSW detection (capture carefully — downstream skills depend on it)

Both source and target standardize on MSW v2 (`http`/`HttpResponse`), so the audit's job is to confirm v2 and record handler coverage — not to adjudicate v1 vs v2. Determine:
- **Whether** MSW is present (`msw` in dependencies).
- **Version** — read the exact version from the lockfile, not just the `^` range in package.json. Confirm it's v2.x. If multiple packages pull different MSW versions, list each.
- **v2 API confirmation** — grep handlers to confirm v2 usage (`import { http, HttpResponse } from 'msw'`, `http.get(...)`, `HttpResponse.json(...)`).
- **v1 stragglers (flag only)** — a monorepo can still hide an old package, so do one quick check for v1 signatures (`rest` import, `res(ctx.json(...))`, `setupWorker`/`setupServer`). You don't expect to find any; if you do, flag it loudly as an exception that needs a one-off v1→v2 translation before those handlers can move. Otherwise just record "v2 confirmed, no v1 usage."
- **Where handlers live** — handler files, the worker/server setup file, `mockServiceWorker.js` location (public dir).
- **How it's wired** — browser worker (dev/demo), node server (tests), or both. Whether it's gated behind an env flag.
- **Coverage** — roughly how many handlers/endpoints are mocked, grouped by domain/feature.

Use the grep patterns in `references/msw-detection.md` to do this reliably.

### 6. Testing stack

Detect test runner (Jest/Vitest), component testing (Testing Library/Enzyme), e2e (Playwright/Cypress), and config files. Note where MSW connects to tests (`setupFiles`/`setupFilesAfterEach`).

### 7. Lint, format, types, CI, and the rest

Capture ESLint, Prettier, Stylelint, Husky/lint-staged, commit hooks, TypeScript strictness, and CI workflows (`.github/workflows`, etc.). Note Node version (`.nvmrc`, engines) and any `.npmrc`/`.pnpmrc`.

### 8. Folder structure

Produce a pruned tree (2–3 levels at root, deeper inside the primary app/packages). Exclude `node_modules`, build output, `.git`. Annotate the purpose of key directories. Use the tree command in `references/audit-commands.md`.

## Output

Write the report to `architecture.<project-slug>.md` in the directory the user specifies (or the project root if unspecified). Pick a short stable slug for the project (e.g. `octagon`, `single-spa-shell`) — the downstream compare skill keys off these files, so make the slug obvious and tell the user the exact filename you wrote.

ALWAYS use this exact top-level structure so two audit outputs are diffable:

```markdown
# Architecture: <Project Name>

> Audited <date> · package manager: <pnpm|npm|...> · monorepo: <yes/no>

## 1. Overview
One paragraph: what this project is, app vs library mix, and the headline stack.

## 2. Workspace & Package Manager
- Manager + version, lockfile, task runner (Nx/Turbo/none)
- Table of packages: path · name · type (app/lib/config) · one-line purpose

## 3. Build & Bundler
Per app: bundler + version, key config (aliases, module federation, externals), tsconfig chain notes. Call out single-spa / module federation explicitly if present.

## 4. Frameworks & Core Libraries
Framework + version, router, state, data-fetching, styling, component libs. Use a table.

## 5. MSW / API Mocking
- Present: yes/no · exact version · **API style: v2 (http/HttpResponse) expected — flag explicitly if any v1 (rest/setupWorker) handlers are found**
- Setup: browser worker / node server / both · env gating
- Handler locations and rough endpoint coverage grouped by feature
- mockServiceWorker.js location
This section MUST be precise — the migration skill builds on it.

## 6. Testing
Runner, component testing, e2e, config files, MSW-in-tests wiring.

## 7. Tooling & Quality
Lint, format, type strictness, git hooks, CI, Node version.

## 8. Folder Structure
Annotated pruned tree.

## 9. Notable Observations
Anything migration-relevant: deviations between packages, legacy patterns, tight couplings, env/config assumptions.
```

Fill every section from observed evidence. If something genuinely isn't present, write "None detected" rather than omitting the section — downstream comparison relies on a consistent shape.

## Reference files
- `references/audit-commands.md` — exact commands per package manager (listing packages, dep trees, tree view) for filesystem/agent environments.
- `references/msw-detection.md` — grep patterns to detect MSW presence, version, and v1-vs-v2 API usage.
