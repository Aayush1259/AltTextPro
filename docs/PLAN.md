# AltTextPro: improvement plan

Order of work for v1.0. Each item says what, why, and how we check it. P0 must ship,
P1 should, P2 could. Work happens on branches, one phase at a time; nothing is pushed
or deployed without the owner's go-ahead.

## Phase 0: protect the paper version (before any code change)

| P | What | Why | Check |
| --- | --- | --- | --- |
| Done | Tagged the paper-era `main` (5f0c671, 2025-01-06) as `v0-paper`; publish the GitHub release from the tag | The paper cites this code; it must stay available exactly as it was | Release page exists; tag points to the January 2025 commit |
| Done | Co-authors agreed to the public relaunch (owner confirmed 2026-11-28); licence: MIT | It is shared work; consent and credit come first | Owner keeps the replies |
| Done | Add `CITATION.cff` and a paper section in the README | Correct citation and credit | GitHub shows "Cite this repository" |

## Phase 1: clean up and make it safe

| P | What | Why | Check |
| --- | --- | --- | --- |
| Done | Removed `backend/app.zip`, the two `.docx`, `.vercel/`, `.vscode/`, `endpoints.py`, unused `validators.py`/`helpers.py`/`exceptions.py`, the broken `pages/api/process-image.js`, `public/index.html`, the unused `next.config.ts`, `yarn.lock`, the Pipfile (now `requirements.txt`) and the `Images/` set (kept in `v0-paper`) | Dead files, unclear image rights, 13 MB of weight | `git ls-files` shows none of them; the repo is under 2 MB |
| Done | Replaced the stale tests with 8 API tests that use fake model calls | They cannot run and give false confidence | Replaced by real tests in Phase 2 |
| Done | Debug off by default, host 127.0.0.1, CORS from `ALLOWED_ORIGINS`, 5 MB and type limits, no raw exception text, `/api/health`; broken `/generate-context` removed; Next.js 15.5.29 (critical advisory fixed; 2 high in build tooling remain until the Next 16 rebuild) | Remote code execution and leak risks | Manual run; grep shows no `debug=True` |
| Done | `.gitignore` for env files, caches, build output; `.env.example` for API and web | Stop secrets and junk entering git | gitleaks clean on full history |

## Phase 2: rebuild the API (FastAPI)

| P | What | Why | Check |
| --- | --- | --- | --- |
| P0 | `api/` package with `POST /v1/describe` and `GET /health` per TRD §3 | A typed, testable service | OpenAPI schema matches the TRD; contract tests pass |
| P0 | Image preparation: validate, strip EXIF, resize ≤ 1024 px | Privacy and cost | Unit tests with images that carry GPS EXIF |
| P0 | Quick mode: one structured call that uses page context; JSON schema validation and one repair retry | Speed, cost, and the paper's "contextual metadata" idea finally used | Tests with mocked provider: valid, invalid, repaired, failed |
| P0 | Paper mode: the original four prompts, verbatim, behind `mode=paper` | Honest comparison with the paper | Same outputs as `v0-paper` for a fixed mocked response |
| P0 | Shared-secret check, global daily cap, error codes | Abuse and cost control | Tests for 401, 429 and `daily_limit` |
| P0 | Mood via the same provider; drop OpenAI | One key, one bill | No `openai` in dependencies |
| P1 | Structured timing logs (no content) | Measure speed honestly | Log lines include `timing_ms` and mode |

## Phase 3: rebuild the web app (Next.js App Router, TypeScript)

| P | What | Why | Check |
| --- | --- | --- | --- |
| P0 | Tool page with upload, samples, context fields and results per TRD §6 | The 60-second path | Playwright: sample → result in one flow |
| P0 | `/api/describe` route with per-IP rate limit, calling the API server-side | Keys and backend never reach the browser | Network tab shows only same-origin calls |
| P0 | All states: waking up, generating, done, error with retry, daily limit | No blank screens | Playwright tests force each state with a mocked API |
| P0 | Accessibility: labels, live announcements, focus moves to results, keyboard only, 375 px | An accessibility tool must be accessible | axe zero violations; manual NVDA pass written up |
| P0 | Method and Privacy pages | Credibility and honesty | Links to DOI and `v0-paper` work |
| P1 | Decorative-image toggle, compare view | Better guidance; shows research judgment | Unit and e2e tests |

## Phase 4: evaluation

| P | What | Why | Check |
| --- | --- | --- | --- |
| P0 | 40 licensed images with page contexts in `eval/manifest.csv` | A fair, shareable test set | Every row has a source URL and licence |
| P0 | `make eval` for quick and paper modes; summary table | Numbers anyone can rerun | Results CSVs committed with date and model |
| P1 | Human ratings from three raters; agreement score | Length alone is not quality | Rating sheet and summary in `eval/` |
| P1 | Model card (`docs/MODEL_CARD.md`) | Intended use and limits stated | Reviewed by the owner |

## Phase 5: CI and deploy

| P | What | Why | Check |
| --- | --- | --- | --- |
| P0 | GitHub Actions: lint, types, tests, audits, gitleaks, build; Dependabot | Keep `main` green and safe | Badge-free README links to the passing workflow |
| P0 | Deploy API to a Hugging Face Docker Space, web to Vercel; secrets in hosts | Live, free or capped | Live URL works after a cold start from a phone |
| P0 | Provider spend limit and uptime monitor | Cost and reliability | Screenshot of settings kept privately by the owner |
| P0 | `docs/DEPLOY.md`, `CHANGELOG.md`, tag `v1.0.0` | Reproducible releases | A clean clone deploys from the docs alone |

## Phase 6: portfolio

| P | What | Why | Check |
| --- | --- | --- | --- |
| P0 | Portfolio card and research page: "Try it" (live URL) and "Code" (repo), and the v0-paper link on the publication | Recruiters try it; reviewers read it | Links work; Playwright test on the portfolio |
| P1 | Case study: before, audit, after | Shows judgment about taking a prototype to product | Published on the portfolio |

## Definition of done for v1.0

A stranger on a phone gets an alt text from a sample image in under 60 seconds, and
the page passes axe and a screen-reader check. CI is green with no high or critical
audit findings. Evaluation numbers are in the README with their date and model. The
`v0-paper` release is untouched, and the co-authors have agreed to the launch.
