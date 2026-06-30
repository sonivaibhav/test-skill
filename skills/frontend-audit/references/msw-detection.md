# MSW Detection

MSW version and API style drive the migration scaffold. **v2 (`http`/`HttpResponse`) is the expected case** — confirm it, and treat v1 detection as a sanity-check for stragglers in the monorepo rather than the main path.

## Is MSW present, and what version?

```bash
grep -E '"msw"' package.json packages/*/package.json apps/*/package.json 2>/dev/null

# Exact installed version (source of truth):
node -p "require('./node_modules/msw/package.json').version" 2>/dev/null
# pnpm monorepo: check the lockfile
grep -E "^\s+/?msw@|msw@" pnpm-lock.yaml | head
```

Expect `2.x`. If you see more than one MSW version resolved across packages, list each — a lone `1.x` straggler means those handlers need v1→v2 translation before they can move.

## Confirm v2 usage (the expected path)

```bash
grep -rn -E "from ['\"]msw['\"]" . --include='*.ts' --include='*.js' | grep -v node_modules | grep -E '\bhttp\b|HttpResponse'
grep -rn -E "http\.(get|post|put|delete|patch)\(" . --include='*.ts' --include='*.js' | grep -v node_modules
grep -rn -E "HttpResponse\.(json|text)\(" . --include='*.ts' --include='*.js' | grep -v node_modules
```
v2 hallmarks: `import { http, HttpResponse } from 'msw'`, `http.get('/api/x', () => HttpResponse.json(...))`, server import from `msw/node`.

## v1 sanity-check (flag if found)

These should return nothing in a clean v2 repo. Any hits mean a v1 handler survived and needs translating:
```bash
grep -rn -E "from ['\"]msw['\"]" . --include='*.ts' --include='*.js' | grep -v node_modules | grep -E '\brest\b'
grep -rn -E "rest\.(get|post|put|delete|patch)\(|res\(\s*ctx\." . --include='*.ts' --include='*.js' | grep -v node_modules
```
If these hit, record the files and call it out prominently in the report — it's the one thing that turns an otherwise clean v2-to-v2 mock port into translation work.

## Where it's wired

```bash
# The browser worker script (public dir)
find . -name 'mockServiceWorker.js' -not -path '*/node_modules/*'

# Setup/entry files
grep -rln -E "setupWorker|setupServer|worker\.start|server\.listen" . --include='*.ts' --include='*.js' | grep -v node_modules

# Env gating (mocks only in dev/demo)
grep -rn -E "worker\.start|enableMocking|VITE_.*MOCK|REACT_APP_.*MOCK|MSW" . --include='*.ts' --include='*.tsx' | grep -v node_modules | head
```

Determine: browser worker (dev/demo), node server (tests), or both — and whether starting it is gated behind an env flag.

## Handler coverage

```bash
# Find handler files
grep -rln -E "rest\.|http\.(get|post|put|delete|patch)" . --include='*.ts' --include='*.js' | grep -v node_modules

# Count endpoints roughly
grep -rhn -E "(rest|http)\.(get|post|put|delete|patch)\(" . --include='*.ts' --include='*.js' | grep -v node_modules | wc -l
```

Group the mocked endpoints by feature/domain (auth, users, billing, etc.) in the report — this grouping is what the migration plan slices against.
