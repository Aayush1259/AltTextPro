# Engineering standards

These rules apply to every project in this folder. Each repo carries a copy at
`docs/STANDARDS.md`; this file is the source. Change it here first, then copy.

Projects in scope: Stock Market Analysis, GreenHealth, AltTextPro, Smart Expense
Tracker. Out of scope, never changed: Aethos AI, User Profiling in Social Media,
TCSS 600 research.

## 1. How work is planned

Nothing is built before it is written down, in this order:

1. **PRD** (`docs/PRD.md`): who it is for, the problem, goals and non-goals, user
   stories, scope for this release, success metrics.
2. **TRD** (`docs/TRD.md`): current architecture and its problems, target
   architecture, data model, APIs, security, testing, deployment, and the decisions
   made with their reasons.
3. **Plan** (`docs/PLAN.md`): the work in phases. Each item says what, why, how
   it will be checked, and its priority (P0 must, P1 should, P2 could).
4. Work is done one phase at a time, on a branch, and the docs are updated in the
   same change when reality differs from the plan.

**Definition of done** for any change:

- It does what the PRD/plan item says, and its acceptance check passes.
- Tests cover it and CI is green.
- No new lint, type or audit (high or critical) findings.
- Docs and README are true after the change.
- It was run and looked at, not only compiled.

## 2. Git

- Branches: `main` is always deployable. Work on `feat/…`, `fix/…`, `docs/…`,
  `chore/…`. One topic per branch.
- Commits: imperative, specific subject under 72 characters ("Fix SQL injection in
  watchlist"), body says why when it is not obvious. Authored by Aayush Modi. No
  tool or assistant names in commits, code or docs.
- Never commit: secrets, `.env`, private keys, databases, datasets, model weights,
  build output, caches (`__pycache__`, `.next`, `node_modules`), zips, office files.
  `.gitignore` covers these from the first commit.
- Nothing is pushed or deployed without the owner's go-ahead.

## 3. Secrets and configuration

- All configuration comes from environment variables. Each repo has `.env.example`
  with every variable, a placeholder value and a one-line comment.
- Keys are never in source, logs, screenshots or error messages.
- Public-by-design keys (Firebase web config) are still read from env and are
  restricted in the provider console (allowed domains, API restrictions).
- A key that was ever committed is treated as leaked: rotate it, then remove it.
  Deleting a file does not remove it from git history.
- Every repo's full history is scanned for secrets (gitleaks) before it goes live, and
  the scan runs in CI afterwards.

## 4. Security baseline

- Passwords: hashed (bcrypt/argon2) or, better, a managed auth provider. Never
  stored or displayed in plain text.
- Databases: parameterised queries or an ORM only. No string-built SQL.
- Sessions and authorisation checked on the server for every request that reads or
  writes user data. A user can read and change only their own data unless the PRD
  says otherwise. Firestore/Storage rules enforce the same.
- Production: debug off, CORS limited to the app's own origins, security headers
  set, rate limits on anything that calls a paid API.
- Uploads: size and type limits, checked on the server; image metadata (EXIF, GPS)
  stripped before an image is stored or sent to any model provider.
- Privacy: each app states what it sends to third parties (Hugging Face, Google,
  OpenAI), what it keeps and for how long. Prefer providers and tiers that do not train
  on user uploads.
- Dependencies: `npm audit` / `pip-audit` in CI; no known critical or high issues on
  `main`. Pin versions with a lockfile. Dependabot on, grouped, minor and patch only.

## 5. Code

General:

- Small modules with one job. No duplicated files that differ by a constant: make it
  a parameter.
- Delete dead code, unused files and stale experiments. Git keeps the history.
- Fail with clear messages; never swallow an exception silently.
- Names say what things are. Comments say why, not what.

Python:

- Python 3.11+, `pyproject.toml`, dependencies pinned (`uv` or `pip-tools`).
- Format and lint with `ruff` (format + check). Type hints on public functions,
  checked with `mypy` or `pyright` in CI.
- Tests with `pytest`; layout `src/<package>/` and `tests/`.

TypeScript / Next.js:

- TypeScript `strict`. ESLint + Prettier. Current supported Next.js release.
- Server code never imports client-only modules and vice versa; secrets only on the
  server.
- Tests: unit with Vitest, end-to-end with Playwright, accessibility with axe.

## 6. Machine learning and data

- Every reported number comes from a script in the repo that anyone can run
  (`make eval` or equivalent), with the dataset, split and date stated.
- Always compare with a simple baseline (for prices: "tomorrow equals today"; for
  classifiers: the majority class).
- Time series: split by time, never shuffle; features use only information available
  before the prediction moment. A test checks for look-ahead leakage.
- Model choice follows the data size. No deep model where a simple one is as good.
- Each model has a short model card: data, intended use, metrics, limits.
- Financial or health output carries a plain disclaimer and is never presented as
  advice or diagnosis. AI-generated text is shown as an editable draft, labelled as
  AI-generated.

Research code (AltTextPro):

- The published version is frozen first: a tagged release (`v0-paper`) with pinned
  model names, prompts, an evaluation script and a `CITATION.cff`. Later changes are
  labelled as going beyond the paper, never as reproducing it.
- Co-authors are credited, and they agree before the code is relaunched as a product
  or given a new licence.

## 7. Design and UX

- One small token set per app (colour, type, spacing, radius) defined once and used
  by name. Text contrast at least 4.5:1 (WCAG 2.2 AA).
- Works at 375 px wide and on a laptop (1366 x 768); no horizontal scrolling.
- Every screen designs its states: loading, empty, error, success, long content.
- Keyboard reachable with visible focus; labelled inputs; alt text on images.
- Motion is purposeful and respects `prefers-reduced-motion`.
- Copy is plain and honest. No "production ready", "AI-powered" or percentages
  without proof.

### The 60-second rule

Every PRD names the first-time visitor on a phone (often a recruiter) as a persona.
On a live app they get the core result in under 60 seconds with no account and no
instructions: sample inputs on the page, a visible "waking up, about 30 s" message on
cold starts, and a clear error with a way out. A repo-only project can be cloned and
run in under 10 minutes from the README alone.

## 8. Documentation and formatting

- README order: one-line pitch, live demo link, screenshot or GIF, what it does,
  how it works (diagram), run locally in three commands or fewer, tests, tech
  stack, results (with how they were measured), limitations, licence.
- Markdown: one H1, sentence-case headings, fenced code with a language, relative
  links, no badge walls, no emoji headings.
- `CHANGELOG.md` with one entry per release. Releases are tagged (`v1.0.0`).
- Docs live in `docs/`. Diagrams as Mermaid in Markdown so they stay editable.

## 9. Testing and CI

- CI on every push and pull request: install from lockfile, lint, type-check, test,
  audit, build. Red CI blocks merging.
- Tests that matter most: the security rules, the money/health/ML logic, and one
  end-to-end happy path per main user flow.
- Coverage is a signal, not a target; critical modules are fully tested.

## 10. Deployment and operations

- Free tiers first. Each live app has: a production URL in the README, environment
  variables set in the host (never in git), a health check, and error logging.
- Paid APIs (Gemini, Hugging Face, OpenAI) behind server-side limits and a monthly
  spend cap in the provider console.
- A deploy is reproducible from `main` with documented steps.
- Free uptime monitoring on every live URL; a budget alert on every paid API, with a
  switch that turns AI features off (with a friendly message) when the cap is reached.
- The portfolio links the live URL as "Try it". A public repo may sit beside it as
  "Code". A private repository is never linked publicly.
- A project with known security problems is taken off the portfolio until fixed.
