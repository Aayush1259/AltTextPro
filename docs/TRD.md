# AltTextPro: technical requirements

Status: draft for v1.0 · Owner: Aayush Modi · Last updated: 2026-12-26 · Rules: `docs/STANDARDS.md`

## 0. What runs today (December 2026)

Flask on the Waitress server, a Next.js page, and Llama 3.2 11B Vision-Instruct through Hugging Face.
Sections 2 onward describe the planned v1.0, which is not built.

| Found by testing | Effect | Fix |
| --- | --- | --- |
| The five model steps were loaded without a lock | Some of the first visitors got an error | One visitor loads them, the others wait |
| An empty model reply was reported as a bad image | The user was told to change a good photo | It now says that the service is unavailable |
| The note in phone photos that says which way is up was ignored | The model saw sideways pictures | The photo is turned first, and its place data is dropped |
| Model calls had no time limit | One stuck call held its place for ever | 60 seconds each |
| The development server was the only way to start | Not meant for the internet | Waitress, 8 images at a time, the others in line |
| The limiter forgot everyone at once after 10,000 visitors | Limits could be reset. The daily limit of 200 already prevented this | It forgets only visitors whose hour is over |

Decisions: limits stay in memory because one copy of the API runs. A second copy needs a shared store
such as Redis. No webhooks, because no outside service has to call the app.

## 1. The January 2025 code

```mermaid
flowchart LR
  U[Browser: Next.js 15.1 pages router] -->|multipart, http://localhost:8000| F[Flask app, debug=True, 0.0.0.0, CORS *]
  F --> C1[Caption: Llama 3.2 11B Vision, 15-25 words]
  F --> C2[Context: Llama 3.2 11B Vision, 150-175 words]
  C2 --> C3[Enhanced context: text pass, 175-200 words]
  C3 --> S[Sentiment: GPT-3.5-turbo JSON]
```

Problems found by reading the code:

| Area | Problem | Effect |
| --- | --- | --- |
| Security | `app.run(host='0.0.0.0', debug=True)` | Werkzeug debugger allows remote code execution if exposed |
| Security | CORS `origins: "*"`, no upload size or type checks, raw exception text returned to clients | Abuse, information leaks |
| Correctness | `/api/generate-context` calls `enhance_context()`, which does not exist, and passes caption text where image bytes are expected | Endpoint always fails |
| Correctness | `frontend/src/pages/api/process-image.js` reads an undefined `response` and forwards a parsed body | Route always throws |
| Correctness | Frontend hard-codes `http://localhost:8000` | Cannot be deployed |
| Fidelity | Contextual metadata from the paper is never sent to the model | Not actually "context-aware" |
| Product | 4 sequential model calls, 150–200 word output | Slow, costly, too long for alt text |
| Product | Sentiment returned as an unparsed JSON string | Front end cannot rely on it |
| Dependencies | Two providers (Hugging Face and OpenAI), GPT-3.5-turbo | Two keys, two bills, an old model |
| Tests | Tests import `LangChainService` and `OpenAIService`, which do not exist | Test suite cannot run |
| Repo | `backend/app.zip`, two `.docx`, `.vercel/`, 100 images (13 MB), `next.config.js` and `next.config.ts`, `yarn.lock` and `package-lock.json`, unused `endpoints.py`, `public/index.html`, stray `"frontend": "file:"` dependency, no licence | Confusing, heavy, unclear rights |
| Audit | Frontend lockfile: 1 critical, 12 high | Known vulnerabilities |

## 2. Target architecture (v1.0)

```mermaid
flowchart LR
  B[Browser] --> W[Next.js app on Vercel: UI + /api/describe route]
  W -->|server-to-server, shared secret| A[FastAPI service on a Hugging Face Docker Space]
  A --> P[Prepare image: validate, strip EXIF, resize]
  P --> M[Vision model via HF Inference Providers]
  M --> J[Validate JSON: alt text, long description, mood]
  J --> A --> W --> B
```

Decisions (ADR summary):

| # | Decision | Why | Alternatives rejected |
| --- | --- | --- | --- |
| 1 | Freeze the current code as release `v0-paper` before any change | Keeps a citable version that matches the paper | Editing history |
| 2 | FastAPI instead of Flask for v1 | Typed request/response models, async (parallel calls), OpenAPI docs for tests | Keep Flask: works, but more hand-written validation |
| 3 | One structured vision call by default ("quick" mode); the paper's 4-stage chain kept as "paper" mode for evaluation | Cuts latency and cost about 4x in calls; lets us compare honestly | Only the chain: slow; only one call: loses the comparison |
| 4 | One provider (Hugging Face) for every stage, mood included | One key, one bill; no OpenAI dependency | GPT for sentiment: extra cost and key |
| 5 | Model name from configuration (`VISION_MODEL`) | Model availability changes; switch without code edits | Hard-coded model |
| 6 | Browser talks only to the Next.js route; the route calls the API with a shared secret | API key and backend URL never reach the browser; one place for rate limits | Browser calls backend directly: exposes the backend, needs open CORS |
| 7 | Next.js App Router + TypeScript, Tailwind tokens; drop styled-components | Matches the portfolio stack; server routes; smaller bundle | Keep pages router + styled-components |
| 8 | No database | Nothing is stored (privacy, cost) | Saving history: out of scope |

## 3. API (FastAPI service)

`POST /v1/describe` (multipart/form-data)

| Field | Type | Rules |
| --- | --- | --- |
| `image` | file | JPEG, PNG or WebP; ≤ 5 MB; ≤ 25 megapixels |
| `page_context` | string, optional | ≤ 1,000 characters |
| `location` | string, optional | ≤ 120 characters |
| `purpose` | enum, optional | `informative`, `functional`, `complex` |
| `mode` | enum | `quick` (default) or `paper` |

Response 200:

```json
{
  "alt_text": "string, aim ≤ 125 characters",
  "long_description": "string",
  "mood": { "dominant": "string", "score": -1.0, "elements": ["string"] },
  "mode": "quick",
  "model": "meta-llama/Llama-3.2-11B-Vision-Instruct",
  "timing_ms": 0
}
```

Errors: JSON `{ "error": { "code": "...", "message": "..." } }` with codes
`invalid_image` (400), `too_large` (413), `rate_limited` (429), `daily_limit` (429),
`model_unavailable` (503), `internal` (500). Messages are written for people; no stack traces.

`GET /health`: `{ "status": "ok", "model": "...", "version": "..." }`, used by the
frontend to show "waking up" and by the uptime monitor.

## 4. Model and prompts

- Prompts live in `api/prompts/` as versioned text files, with the paper's original
  prompts kept verbatim for `paper` mode.
- Quick mode asks for JSON with `alt_text`, `long_description` and `mood`, includes
  any page context, location and purpose, and tells the model to refer to people
  generically and never guess identity, ethnicity or health.
- Output is validated against a schema. If it is invalid, the service retries once
  with a repair prompt; if it fails again it returns `model_unavailable`.
- Temperature and max tokens are configuration, logged with each eval run.

## 5. Security and privacy

- Configuration from environment: `HF_TOKEN`, `VISION_MODEL`, `API_SHARED_SECRET`,
  `ALLOWED_ORIGIN`, `DAILY_REQUEST_CAP`, `RATE_LIMIT_PER_IP`. `.env.example` lists all.
- Debug off in every deployed environment; the service runs under `uvicorn`/`gunicorn`.
- The API accepts requests only with the shared secret header; CORS is not needed
  because the browser never calls it.
- Rate limits: per IP in the Next.js route (for example 10 per hour) and a global
  daily cap in the API. Past the cap, the UI says "Daily limit reached, try tomorrow".
- Images are read in memory, validated with Pillow, EXIF stripped, resized to at
  most 1024 px, sent to the provider, then discarded. Logs hold timings and error
  codes only, never image data or user text.
- Security headers and a CSP on the frontend. Dependency audit and gitleaks in CI.

## 6. Frontend

- Pages: `/` (tool), `/method` (pipeline, paper, how v1 differs, compare view),
  `/privacy`.
- Components: upload area (a real `<input type="file">` with a visible label, drag
  and drop, paste), sample image picker, context fields, result panel (editable
  textarea for alt text with live character count, Copy button with announced
  confirmation), long description, mood.
- States: idle, validating, waking up (from `/health`), generating (with
  `aria-busy`), done (focus moves to the result heading and is announced), error (what
  failed and a Retry button), daily limit.
- Accessibility: WCAG 2.2 AA, 375 px first, keyboard only, visible focus,
  `prefers-reduced-motion`, results announced in a polite live region.

## 7. Evaluation

- `eval/images/`: 40 images with known licences (CC0 or public domain), each with a
  source URL and a short page context in `eval/manifest.csv`. The current 100 images
  stay in the `v0-paper` release only, because their sources are not recorded.
- `make eval MODE=quick|paper` writes `eval/results/<date>-<mode>.csv` with alt text,
  length, timing and model, plus a summary table.
- Human rating sheet (accuracy, usefulness, 1–5) for at least three raters; the
  summary script reports means and agreement.
- Results are published in the README only after they are produced, with the date,
  model and image set.

## 8. Testing and CI

- API: pytest with the provider client mocked; tests for every error code, schema
  validation, EXIF stripping, size limits, rate limit and daily cap.
- Frontend: Vitest for components; Playwright end-to-end with the API mocked; axe on
  every page at 375 px and 1280 px.
- CI (GitHub Actions): lint (ruff, eslint), type-check (mypy, tsc), tests, `pip-audit`,
  `npm audit --audit-level=high`, gitleaks, build. Dependabot for minor and patch updates.

## 9. Deployment

| Part | Host | Notes |
| --- | --- | --- |
| Frontend | Vercel Hobby | Env: `API_URL`, `API_SHARED_SECRET`, rate limit settings |
| API | Hugging Face Docker Space (free CPU) | Sleeps when idle, so the UI shows a waking-up message. Secrets in Space settings |
| Monitoring | A free uptime monitor on `/health` | Alert to the owner's email |

Steps live in `docs/DEPLOY.md`. Every deploy comes from `main`.

## 10. Repository layout (target)

```text
AltTextPro/
  api/            FastAPI service (src/alttextpro/, tests/, prompts/, Dockerfile, pyproject.toml)
  web/            Next.js app (app/, components/, tests/, package.json)
  eval/           manifest.csv, images/, scripts, results/
  docs/           PRD, TRD, PLAN, STANDARDS, DEPLOY, accessibility, model card
  CITATION.cff  LICENSE  CHANGELOG.md  README.md
```

## 11. Risks

| Risk | Likelihood | Mitigation |
| --- | --- | --- |
| Llama 3.2 11B Vision not available, or costly, on HF | Medium | `VISION_MODEL` config; evaluate one fallback model; daily cap |
| Free Space cold starts feel broken | High | `/health` check and a clear waiting message; sample results cached in the page as a preview |
| Abuse or cost spike | Medium | Shared secret, per-IP limits, daily cap, provider spend limit |
| Harmful or wrong descriptions | Medium | Generic references to people, "check before publishing" label, editable output |
| Co-authors object to relaunch | Low | Ask first; credit everyone; keep `v0-paper` intact |
