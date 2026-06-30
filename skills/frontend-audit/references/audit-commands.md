# Audit Commands

Run these in an agent/terminal environment with filesystem access. Prefer reading config files directly; use commands to confirm resolved versions and the actual dependency graph (the lockfile is the source of truth for versions, not the `^range` in package.json).

## Detect package manager

```bash
ls -1 | grep -E 'pnpm-lock.yaml|package-lock.json|yarn.lock'
cat package.json | grep -E '"packageManager"|"workspaces"'
[ -f pnpm-workspace.yaml ] && cat pnpm-workspace.yaml
cat .nvmrc 2>/dev/null; cat .npmrc .pnpmrc 2>/dev/null
```

## List workspace packages

pnpm:
```bash
pnpm -r list --depth -1            # every workspace package
pnpm m ls --json | head            # machine-readable
```

npm workspaces:
```bash
npm query .workspace               # JSON of all workspaces
npm ls --workspaces --depth 0
```

yarn berry:
```bash
yarn workspaces list --json
```

If commands aren't available, derive packages from the workspace globs by listing each glob's `package.json`:
```bash
find . -path ./node_modules -prune -o -name package.json -print | grep -v node_modules
```

## Resolve actual installed versions

Read from the lockfile rather than trusting ranges. Quick checks:
```bash
# pnpm
pnpm why msw -r 2>/dev/null
grep -A2 -E "^\s+msw@" pnpm-lock.yaml | head

# npm
npm ls msw --all 2>/dev/null
node -p "require('./node_modules/msw/package.json').version" 2>/dev/null
```

Repeat the `node -p` trick for any tool whose exact version matters (vite, webpack, react, vitest, jest, single-spa).

## Bundler / build config discovery

```bash
find . -path ./node_modules -prune -o \( \
  -name 'vite.config.*' -o -name 'webpack.config.*' -o -name 'rspack.config.*' \
  -o -name 'rollup.config.*' -o -name 'tsup.config.*' -o -name 'tsconfig*.json' \
  -o -name '*single-spa*' \) -print | grep -v node_modules
```

For module federation, grep for it:
```bash
grep -rl --include='*.*js' --include='*.ts' -E 'ModuleFederationPlugin|@module-federation|exposes|remotes' src/ packages/ apps/ 2>/dev/null
```

For single-spa root config / import maps:
```bash
grep -rl -E 'single-spa|registerApplication|import-map|@single-spa' . --include='*.ts' --include='*.js' --include='*.html' 2>/dev/null | grep -v node_modules
```

## Folder tree (pruned)

```bash
# Root, 2 levels
find . -maxdepth 2 -type d -not -path '*/node_modules*' -not -path '*/.git*' -not -path '*/dist*' -not -path '*/build*' | sort

# Or, if `tree` is installed:
tree -L 3 -I 'node_modules|dist|build|.git|coverage'
```

## CI and hooks

```bash
ls -1 .github/workflows 2>/dev/null
cat .husky/* 2>/dev/null
grep -E 'lint-staged|husky|simple-git-hooks' package.json
```
