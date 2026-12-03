# FinBot v2 — Repository & Code Restructure Proposal

**Status:** Proposal only (no files moved or modified)  
**Target:** FinBot v2 architecture as defined in [`docs/PLAN.md`](../PLAN.md) and addressing structural/deployment findings in [`docs/AUDIT_V1.md`](../AUDIT_V1.md)

---

## 1. Full Proposed Repository Tree

```text
FinBot/
├── AGENTS.md                         # Repo-wide rules & invariants for AI coding agents
├── README.md                         # Verified v2 overview, setup, limitations, real numbers
├── pyproject.toml                    # Single Python dependency & tool config (uv)
├── uv.lock                           # Locked Python dependencies (committed)
├── run.py                            # Local dev launcher (backend, frontend, --monitoring)
├── .env                              # Local secrets only (git-ignored)
├── .env.example                      # Committed template of required secret env vars
├── .gitignore                        # Ignores data/, .venv/, .env, frontend/.next/, etc.
├── docker-compose.yml                # Full stack orchestration (backend, frontend, monitoring)
│
├── .github/
│   └── workflows/
│       └── ci.yml                    # PR + main CI (uv pytest, ruff/lint, next build)
│
├── config/                           # Versioned non-secret YAML domain data & conventions
│   ├── metric_aliases.yaml           # Canonical metrics -> raw label aliases
│   ├── schedule_iii.yaml             # Schedule III (BS/P&L) & Ind AS 7 (CF) line-item map
│   └── ratio_conventions.yaml        # Default ratio conventions (e.g., ROE avg vs closing)
│
├── data/                             # ALL runtime/generated state (git-ignored except .gitkeep)
│   ├── .gitkeep                      # Keeps empty data/ dir in git
│   ├── db/
│   │   ├── finbot.db                 # SQLite: companies, documents, jobs, facts (NOT rebuildable)
│   │   └── sessions.db               # SQLite: chat sessions & messages (NOT rebuildable)
│   ├── uploads/                      # Immutable original files stored by <doc_id> (NOT rebuildable)
│   ├── chroma/                       # ChromaDB vector index (REBUILDABLE from uploads + finbot.db)
│   ├── logs/                         # Structured JSON logs (finbot.json for Promtail)
│   ├── tmp/                          # Per-job temporary working directories (ephemeral)
│   └── cache/                        # Model/render/extraction caches (ephemeral)
│
├── backend/
│   ├── Dockerfile                    # Backend container image (build context: repo root)
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                   # FastAPI entrypoint, lifespan (model/db init), CORS, metrics
│   │   ├── config.py                 # Single Settings object (tunables + FINBOT_DATA_DIR)
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── deps.py               # Shared FastAPI dependencies (DB, settings, auth later)
│   │   │   └── routes/
│   │   │       ├── __init__.py
│   │   │       ├── companies.py      # Company CRUD & corpus/period inventory
│   │   │       ├── upload.py         # Staged upload -> detect -> preview -> publish -> status
│   │   │       ├── query.py          # /query & /analyze endpoints
│   │   │       ├── sessions.py       # Session CRUD & PDF report export
│   │   │       └── voice.py          # Audio transcription endpoint
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── schemas.py            # API request/response Pydantic models
│   │   │   ├── facts.py              # Typed Fact, Period, Unit, Basis, Conflict models
│   │   │   └── query_plan.py         # Typed dispatcher plan schema (lookup/calc/text/mixed)
│   │   ├── storage/
│   │   │   ├── __init__.py
│   │   │   ├── database.py           # finbot.db connection, migrations, transactions, FK pragmas
│   │   │   ├── fact_store.py         # Fact writes, eligibility checks, conflict precedence
│   │   │   ├── document_repo.py      # Companies, immutable doc versions, job state machine
│   │   │   ├── sessions_db.py        # Chat sessions & messages persistence
│   │   │   └── vector_store.py       # Rebuildable ChromaDB wrapper (version-scoped queries)
│   │   ├── ingestion/
│   │   │   ├── __init__.py
│   │   │   ├── pipeline.py           # Staged orchestrator (upload -> detect -> extract -> publish)
│   │   │   ├── detector.py           # Detect doc type, company, FY/quarter, basis, unit from content
│   │   │   ├── pdf_text.py           # Page-by-page PDF text layer extraction (rejects scanned)
│   │   │   ├── concall.py            # Continuous speaker/role transcript parser
│   │   │   └── chunker.py            # Section/heading-aware prose & transcript chunker
│   │   ├── extraction/
│   │   │   ├── __init__.py
│   │   │   ├── statement_locator.py  # Locate & join multi-page primary statements by heading
│   │   │   ├── pdf_statements.py     # pdfplumber/Docling table extraction -> raw rows
│   │   │   ├── screener_excel.py     # Validated Screener Excel adapter & reconciliation
│   │   │   ├── number_parser.py      # Indian commas, brackets, dashes, per-row unit exceptions
│   │   │   └── validator.py          # Totals checks, eligibility marking, column quarantine
│   │   ├── embedding/
│   │   │   ├── __init__.py
│   │   │   └── embedder.py           # bge-large-en-v1.5 loader (lifespan-managed, CUDA)
│   │   ├── retrieval/
│   │   │   ├── __init__.py
│   │   │   └── retriever.py          # Strict company/period/active-version search + min-score gate
│   │   ├── query/
│   │   │   ├── __init__.py
│   │   │   ├── dispatcher.py         # Typed query classifier/planner (gpt-4.1-mini + fallback)
│   │   │   └── validator.py          # Validate requested metrics/periods against fact store
│   │   ├── calculation/
│   │   │   ├── __init__.py
│   │   │   ├── formulas.py           # Tested Python financial functions (growth, margins, ratios)
│   │   │   ├── engine.py             # Deterministic operand fetch -> compute -> explicit status
│   │   │   └── charts.py             # Chart spec builder (nulls for missing, typed units)
│   │   ├── answer/
│   │   │   ├── __init__.py
│   │   │   ├── synthesizer.py        # Grounded narrative generation over verified facts/chunks
│   │   │   ├── prompts.py            # Prompt templates (retrieved text marked untrusted)
│   │   │   ├── citations.py          # Per-claim evidence attachment & verification
│   │   │   └── pdf_export.py         # Escaped ReportLab PDF report generator
│   │   └── observability/
│   │       ├── __init__.py
│   │       ├── metrics.py            # Prometheus counters/histograms (LLM, ingestion, Chroma)
│   │       └── token_tracker.py      # Shared OpenAI client wrapper / token & cost tracking
│   └── tests/                        # Backend tests (unit, regression, extraction fixtures)
│       ├── __init__.py
│       ├── conftest.py
│       ├── unit/                     # Fast isolated unit tests (formulas, parser, charts, dispatcher)
│       ├── regression/               # Bug-for-bug regression tests from AUDIT_V1.md
│       └── fixtures/                 # Anonymized/minimal PDF/Excel extraction test fixtures
│
├── frontend/
│   ├── Dockerfile                    # Next.js standalone container image
│   ├── .dockerignore
│   ├── .gitignore
│   ├── .env.local                    # Local frontend env (git-ignored)
│   ├── package.json
│   ├── package-lock.json
│   ├── next.config.ts
│   ├── tsconfig.json
│   ├── eslint.config.mjs
│   ├── postcss.config.mjs
│   ├── public/
│   ├── lib/
│   │   ├── api.ts                    # Typed API client
│   │   └── types.ts                  # Shared TypeScript interfaces (moved from components/)
│   └── app/
│       ├── layout.tsx
│       ├── globals.css
│       ├── page.tsx
│       ├── favicon.ico
│       ├── context/
│       │   └── SessionContext.tsx    # Session state with request cancellation & rollback
│       └── components/
│           ├── layout/               # App shell & navigation
│           │   ├── FinbotDashboard.tsx
│           │   ├── Sidebar.tsx
│           │   ├── CompanyCard.tsx
│           │   └── SessionsRail.tsx
│           ├── chat/                 # Query, response, citations
│           │   ├── ChatWindow.tsx
│           │   ├── InputBar.tsx
│           │   └── CitationBadge.tsx
│           ├── corpus/               # Document upload, preview, status
│           │   ├── UploadModal.tsx
│           │   └── CorpusStatus.tsx
│           └── analytics/            # KPIs & PDF report modal
│               ├── KPICards.tsx
│               └── ReportConfigModal.tsx
│
├── monitoring/
│   ├── docker-compose.monitoring.yml # Standalone monitoring stack
│   ├── grafana/
│   ├── loki/
│   ├── prometheus/
│   └── promtail/
│       └── promtail-config.yml       # Scrapes /var/log/finbot/finbot.json
│
├── benchmarks/                       # Held-out & retrieval evaluation (v2)
│   ├── .gitkeep
│   ├── questions/                    # Frozen CA questions & Polycab held-out set
│   ├── runners/                      # Reproducible eval runner & scorer (manifest-driven)
│   └── runs/                         # Immutable timestamped run artifacts (git-ignored or selective)
│
├── experiments/                      # Time-boxed v2 retrieval/extraction experiments
│   └── LOG.md                        # Date, commit, change, metrics, decision
│
├── docs/
│   ├── PLAN.md
│   ├── AUDIT_V1.md
│   └── architecture/
│       ├── PROPOSAL_restructure.md   # This proposal
│       ├── current.md                # How the system works right now
│       ├── target.md                 # v2 target architecture
│       └── improvements/
│           ├── planned/              # One markdown file per planned improvement
│           └── completed/            # Moved here with date + commit when done
│
└── legacy/
    ├── README.md
    └── v1/                           # Retired v1 benchmarks & tests/questions
```

---

## 2. Rationale for Major Decisions

- **Top-level separation (`backend/`, `frontend/`, `config/`, `data/`, `monitoring/`, `benchmarks/`, `experiments/`, `docs/`, `legacy/`):** Each concern has one obvious home. Keeping `pyproject.toml`, `uv.lock`, `run.py`, and `AGENTS.md` at the repo root gives developers and CI one entry point without nesting Python tooling inside `backend/`.
- **Docker file placement (`docker-compose.yml` at root; `Dockerfile` inside `backend/` and `frontend/`):** This is the standard monorepo convention. Service-specific build instructions stay next to their code (`backend/Dockerfile`, `frontend/Dockerfile`), while multi-service orchestration (`docker-compose.yml`) sits at the root. For `backend/Dockerfile`, using the repo root as the Compose build context allows copying `pyproject.toml`, `uv.lock`, and `config/` cleanly without duplicating dependency files into `backend/`.
- **Single `data/` directory at repo root:** Moving uploads, SQLite DBs, Chroma, logs, temp dirs, and caches out of `backend/` prevents code directories from accumulating mutable state, eliminates the 5-way Chroma directory sprawl, and makes backups trivial (back up `data/db/` and `data/uploads/`; `data/chroma/`, `data/tmp/`, and `data/cache/` are disposable/rebuildable).
- **Splitting `backend/app/core/` by pipeline stage:** Separating `ingestion/`, `extraction/`, `embedding/`, `retrieval/`, `query/`, `calculation/`, `answer/`, and `storage/` enforces the v2 boundary between **verified numeric facts** (SQLite) and **untrusted narrative text** (Chroma), and prevents circular imports between API routes, DB, and ML models.
- **Root `config/` for YAML domain files vs `backend/app/config.py` for tunables:** Financial mappings (`metric_aliases.yaml`, `schedule_iii.yaml`, `ratio_conventions.yaml`) are domain artifacts reviewed by a human/CA, not Python code. Keeping them in root `config/` lets you inspect or version them independently of `backend/app/config.py` (which holds model names, chunk sizes, thresholds, and `FINBOT_DATA_DIR`), while `.env` holds secrets only (`OPENAI_API_KEY`, auth secrets).
- **`docs/architecture/improvements/{planned,completed}/`:** Tracking one improvement per file and moving it from `planned/` to `completed/` with date and commit gives an auditable changelog tied directly to git history, complementing `experiments/LOG.md`.

---

## 3. Runtime Data Design (`data/`)

### Subfolders & Durability

| Subfolder | Contents | Rebuildable? | Git-ignored? |
| :--- | :--- | :--- | :--- |
| `data/db/` | `finbot.db` (companies, docs, jobs, facts), `sessions.db` | **No** (source of truth) | Yes (`data/*`, `!data/.gitkeep`) |
| `data/uploads/` | Immutable original PDFs/Excels stored as `<doc_id>.<ext>` | **No** (original evidence) | Yes |
| `data/chroma/` | ChromaDB vector index (version-tagged text chunks) | **Yes** (rebuild from `uploads/` + `finbot.db`) | Yes |
| `data/logs/` | `finbot.json` (structured loguru output for Promtail) | Ephemeral | Yes |
| `data/tmp/` | Per-job scratch dirs (`data/tmp/<job_id>/`) | Ephemeral | Yes |
| `data/cache/` | Model/render/extraction caches | Ephemeral | Yes |

### What must NEVER go in `data/`
- Source code, YAML domain mappings (`config/`), benchmark question sets (`benchmarks/`), or secrets (`.env`).
- Hand-edited or manually injected facts/chunks.

### Configuration
- One setting in `backend/app/config.py`: `DATA_DIR: Path = Path(os.getenv("FINBOT_DATA_DIR", ROOT_DIR / "data"))`.
- All runtime paths (`DB_PATH`, `SESSIONS_DB_PATH`, `UPLOAD_DIR`, `CHROMA_DIR`, `LOG_DIR`, `TMP_DIR`, `CACHE_DIR`) derive from `DATA_DIR`. No module constructs `BASE_DIR / "chroma_store"` or `BASE_DIR / "data"` independently (fixes `AUDIT_V1.md` T14).

---

## 4. Docs & Improvement File Template

### `docs/` Layout
- `docs/PLAN.md` — Frozen v2 revamp plan and scope gates.
- `docs/AUDIT_V1.md` — Archival v1 audit (105 findings).
- `docs/architecture/current.md` — Accurate description of what is currently implemented and running.
- `docs/architecture/target.md` — v2 target architecture (fact store + rebuildable index + typed dispatcher).
- `docs/architecture/improvements/planned/<nnn>-<slug>.md` — Pending improvements.
- `docs/architecture/improvements/completed/<nnn>-<slug>.md` — Completed improvements.
- `experiments/LOG.md` — Chronological table of extraction/retrieval experiments (date, commit, config, metrics, decision).
- `benchmarks/` — Held-out question sets, runner/scorer, and immutable run manifests.

### Template for an Improvement File (`docs/architecture/improvements/planned/<nnn>-<slug>.md`)

```markdown
# <NNN>: <Short Imperative Title>

- **Status:** planned | completed
- **Audit / Plan Refs:** e.g., D01–D07, PLAN.md §Primary statement extraction
- **Completed Date:** YYYY-MM-DD (fill when moving to `completed/`)
- **Commit:** `<short-sha>` (fill when moving to `completed/`)

## Problem
2–3 sentences describing what is broken or missing.

## Design / Scope
Bullet list of the exact modules, schemas, or behaviors to change.

## Verification
Exact command(s) or test(s) that prove this improvement is done (e.g., `uv run pytest backend/tests/regression/test_number_parser.py`).
```

---

## 5. Complete Old Path → New Path Mapping

### Root, Config, Docs & Monitoring

| Old Path | New Path | Action / Notes |
| :--- | :--- | :--- |
| `.github/workflows/ci.yml` | `.github/workflows/ci.yml` | Keep, update paths & `uv` commands |
| `.gitignore` | `.gitignore` | Keep, update ignored `data/` paths |
| `README.md` | `README.md` | Keep, rewrite for v2 in Sunday milestone |
| `docker-compose.yml` | `docker-compose.yml` | Keep, update build context & `data/` mounts |
| `pyproject.toml` | `pyproject.toml` | Keep at root |
| `run.py` | `run.py` | Keep at root (or `scripts/` if preferred; root is simplest) |
| `.env` | `.env` | Keep at root (secrets only) |
| `benchmarks/.gitkeep` | `benchmarks/.gitkeep` | Keep |
| `docs/PLAN.md` | `docs/PLAN.md` | Keep |
| `docs/AUDIT_V1.md` | `docs/AUDIT_V1.md` | Keep |
| `monitoring/*` | `monitoring/*` | Keep (`promtail-config.yml` unchanged inside container) |
| `legacy/*` | `legacy/*` | Keep as-is |

### Backend (`backend/`)

| Old Path | New Path | Action / Notes |
| :--- | :--- | :--- |
| `backend/Dockerfile` | `backend/Dockerfile` | Keep, update to `uv sync --locked` & `app.main:app` |
| `backend/requirements.txt` | **Delete** | Replaced by root `pyproject.toml` + `uv.lock` |
| `backend/requirements-dev.txt` | **Delete** | Replaced by `[dependency-groups] dev` in `pyproject.toml` |
| `backend/companies.json` | **Replaced in v2** | Replaced by `companies` table in `data/db/finbot.db` |
| `backend/sessions.db` | `data/db/sessions.db` | Move out of `backend/` (later merge or keep in `data/db/`) |
| `backend/chroma_store/` | `data/chroma/` | Move out of `backend/` (rebuildable in v2) |
| `backend/data/uploads/` | `data/uploads/` | Move out of `backend/` |
| `backend/logs/` | `data/logs/` | Move out of `backend/` |
| `backend/tmp_images/` | `data/tmp/` | Move out of `backend/` |
| `backend/main.py` | `backend/app/main.py` | Move inside `app/` package |
| `backend/config.py` | `backend/app/config.py` | Move inside `app/`, centralize `DATA_DIR` & tunables |
| `backend/pdf_export.py` | `backend/app/answer/pdf_export.py` | Move to `answer/`, escape ReportLab markup (T03) |
| `backend/app/api/routes/companies.py` | `backend/app/api/routes/companies.py` | Keep |
| `backend/app/api/routes/query.py` | `backend/app/api/routes/query.py` | Keep |
| `backend/app/api/routes/sessions.py` | `backend/app/api/routes/sessions.py` | Keep |
| `backend/app/api/routes/upload.py` | `backend/app/api/routes/upload.py` | Keep (add preview/publish endpoints) |
| `backend/app/api/routes/voice.py` | `backend/app/api/routes/voice.py` | Keep |
| `backend/app/models/schemas.py` | `backend/app/models/schemas.py` | Keep (split `facts.py`, `query_plan.py` alongside) |
| `backend/app/db/sessions_db.py` | `backend/app/storage/sessions_db.py` | Move `db/` → `storage/` |
| `backend/app/db/vector_store.py` | `backend/app/storage/vector_store.py` | Move `db/` → `storage/` |
| `backend/app/core/ingestor.py` | `backend/app/ingestion/pipeline.py` | Refactor into staged, idempotent orchestrator |
| `backend/app/core/ingest_concall.py` | `backend/app/ingestion/concall.py` | Move to `ingestion/`, remove hardcoded speaker names |
| `backend/app/core/chunker.py` | `backend/app/ingestion/chunker.py` | Move to `ingestion/` |
| `backend/app/core/pdf_processor.py` | `backend/app/ingestion/pdf_text.py` + `backend/app/extraction/pdf_statements.py` | Split text extraction from statement table extraction |
| `backend/app/core/excel_processor.py` | `backend/app/extraction/screener_excel.py` | Move to `extraction/`, validate layout & preserve periods |
| `backend/app/core/embedder.py` | `backend/app/embedding/embedder.py` | Move to `embedding/`, load in FastAPI lifespan |
| `backend/app/core/rag.py` | `backend/app/retrieval/retriever.py` + `backend/app/answer/synthesizer.py` | Split retrieval from answer synthesis |
| `backend/app/core/router_agent.py` | `backend/app/query/dispatcher.py` | Replace with typed query dispatcher |
| `backend/app/core/clarifier_agent.py` | `backend/app/query/dispatcher.py` | Fold multi-part decomposition into typed plan |
| `backend/app/core/calculation_agent.py` | `backend/app/calculation/formulas.py` + `backend/app/calculation/engine.py` | Split pure Python formulas from fact-store execution |
| `backend/app/core/chart_builder.py` | `backend/app/calculation/charts.py` | Move to `calculation/` |
| `backend/app/core/build_prompt.py` | `backend/app/answer/prompts.py` | Move to `answer/` |
| `backend/app/core/build_prompt_restored.py` | **Delete** | Dead file (contains null bytes, unimported) |
| `backend/app/core/metrics.py` | `backend/app/observability/metrics.py` | Move to `observability/` |
| `backend/app/core/token_tracker.py` | `backend/app/observability/token_tracker.py` | Move to `observability/` |
| `backend/tests/test_calculation_agent.py` | `backend/tests/unit/test_formulas.py` | Move & update to test v2 `calculation/` |
| `backend/tests/test_chart_builder.py` | `backend/tests/unit/test_charts.py` | Move & remove Sales-substitution assertions |
| `backend/tests/test_clarifier_agent.py` | `backend/tests/unit/test_dispatcher.py` | Move & update to test v2 `query/` |
| `backend/tests/test_router_agent.py` | `backend/tests/unit/test_dispatcher.py` | Merge into `test_dispatcher.py` |

### Frontend (`frontend/`)

| Old Path | New Path | Action / Notes |
| :--- | :--- | :--- |
| `frontend/lib/api.ts` | `frontend/lib/api.ts` | Keep |
| `frontend/app/components/finbot-types.ts` | `frontend/lib/types.ts` | Move types out of `components/` |
| `frontend/app/context/SessionContext.tsx` | `frontend/app/context/SessionContext.tsx` | Keep |
| `frontend/app/components/FinbotDashboard.tsx` | `frontend/app/components/layout/FinbotDashboard.tsx` | Group under `layout/` |
| `frontend/app/components/Sidebar.tsx` | `frontend/app/components/layout/Sidebar.tsx` | Group under `layout/` |
| `frontend/app/components/CompanyCard.tsx` | `frontend/app/components/layout/CompanyCard.tsx` | Group under `layout/` |
| `frontend/app/components/SessionsRail.tsx` | `frontend/app/components/layout/SessionsRail.tsx` | Group under `layout/` |
| `frontend/app/components/ChatWindow.tsx` | `frontend/app/components/chat/ChatWindow.tsx` | Group under `chat/` |
| `frontend/app/components/InputBar.tsx` | `frontend/app/components/chat/InputBar.tsx` | Group under `chat/` |
| `frontend/app/components/CitationBadge.tsx` | `frontend/app/components/chat/CitationBadge.tsx` | Group under `chat/` |
| `frontend/app/components/UploadModal.tsx` | `frontend/app/components/corpus/UploadModal.tsx` | Group under `corpus/` |
| `frontend/app/components/CorpusStatus.tsx` | `frontend/app/components/corpus/CorpusStatus.tsx` | Group under `corpus/` |
| `frontend/app/components/KPICards.tsx` | `frontend/app/components/analytics/KPICards.tsx` | Group under `analytics/` |
| `frontend/app/components/ReportConfigModal.tsx` | `frontend/app/components/analytics/ReportConfigModal.tsx` | Group under `analytics/` |
| All other `frontend/` root/config/public files | Same path | Keep unchanged |

---

## 6. Cross-Cutting Changes Required by the Moves

1. **Python imports & entrypoint:**
   - Moving `backend/main.py` → `backend/app/main.py` and `backend/config.py` → `backend/app/config.py` changes imports from `from config import settings` to `from app.config import settings` (and `uvicorn app.main:app` instead of `uvicorn main:app`), with `PYTHONPATH=backend` or `pythonpath = ["backend"]` in `[tool.pytest.ini_options]` in `pyproject.toml`.
2. **`run.py`:**
   - Update uvicorn target from `main:app` to `app.main:app`.
   - Ensure `run.py` passes `--host 0.0.0.0 --port 8000` without `--reload`.
3. **`backend/Dockerfile`:**
   - Change `COPY` to read `pyproject.toml` and `uv.lock` from the repo-root build context, install with `uv sync --locked --no-dev`, copy `backend/app/` and `config/`, create `/app/data/{db,uploads,chroma,logs,tmp,cache}`, and run `CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]`.
4. **`docker-compose.yml`:**
   - Change `backend.build` to `context: .`, `dockerfile: backend/Dockerfile`.
   - Replace the 5 separate backend bind mounts (`chroma_store`, `data`, `logs`, `companies.json`, `sessions.db`) with one mount: `./data:/app/data`, plus `FINBOT_DATA_DIR=/app/data`.
   - Update `promtail` volume from `./backend/logs:/var/log/finbot:ro` to `./data/logs:/var/log/finbot:ro` (note: `monitoring/promtail/promtail-config.yml` still reads `/var/log/finbot/finbot.json`, so only the host-side mount path changes; `monitoring/docker-compose.monitoring.yml` needs its relative path updated to `../data/logs:/var/log/finbot:ro`).
5. **`.github/workflows/ci.yml`:**
   - Trigger on `pull_request` as well as `push` to `main`.
   - Add `pyproject.toml`, `uv.lock`, and `config/**` to `detect-changes` backend filter.
   - Replace `pip install -r requirements*.txt` with `uv sync --locked` and run `uv run pytest backend/tests/ -v` from repo root.
   - Remove `continue-on-error: true` from `npm run lint` once lint errors are fixed.
   - Update `backend-build` Docker context to `.` with `file: ./backend/Dockerfile`.
6. **`.gitignore`:**
   - Replace `backend/data/`, `backend/chroma_store/`, `backend/companies.json`, `backend/sessions.db`, `backend/logs/` with `data/*` and `!data/.gitkeep`, plus `.venv/` (alongside `venv/` during transition).

---

## 7. Step-by-Step Migration Plan

Each step is small, reversible, and verified before moving on (`uv run pytest` passes and `python run.py --all` answers a question):

1. **Step 1 — Unify environment & CI (`pyproject.toml` + `uv.lock`):**
   - Generate `uv.lock` (`uv lock`), install `.venv` (`uv sync --locked`), delete `backend/requirements.txt` and `backend/requirements-dev.txt`, and update `backend/Dockerfile` + `.github/workflows/ci.yml` to use `uv`.
   - *Verify:* `uv run pytest backend/tests/ -v` passes; `.\.venv\Scripts\python.exe run.py --all` starts and answers a question.
2. **Step 2 — Centralize runtime `data/` directory:**
   - Create `data/{db,uploads,chroma,logs,tmp,cache}` and `data/.gitkeep`; add `FINBOT_DATA_DIR` to `config.py`; move `backend/chroma_store`, `backend/data/uploads`, `backend/logs`, `backend/sessions.db` into `data/`; update `docker-compose.yml`, `monitoring/docker-compose.monitoring.yml`, and `.gitignore`.
   - *Verify:* `uv run pytest` passes; `python run.py --all` answers a question using `data/chroma` and `data/db/sessions.db`.
3. **Step 3 — Move `main.py`, `config.py`, `pdf_export.py` into `backend/app/` & remove dead code:**
   - Delete `backend/app/core/build_prompt_restored.py`. Move `main.py` and `config.py` into `backend/app/`; update imports, `run.py` (`app.main:app`), `Dockerfile`, and `pyproject.toml` (`[tool.pytest.ini_options] pythonpath = ["backend"]`).
   - *Verify:* `uv run pytest` passes; `python run.py --all` answers a question.
4. **Step 4 — Reorganize `backend/app/core/` & `db/` into v2 stage packages:**
   - Move existing modules one package at a time (`storage/`, `observability/`, `embedding/`, `ingestion/`, `extraction/`, `retrieval/`, `query/`, `calculation/`, `answer/`), keeping thin re-export shims only within a single PR if needed and updating all imports + `backend/tests/{unit,regression,fixtures}/`.
   - *Verify:* `uv run pytest` passes after each package move; `python run.py --all` answers a question.
5. **Step 5 — Reorganize `frontend/` components & types:**
   - Move `finbot-types.ts` → `frontend/lib/types.ts` and group `app/components/` into `layout/`, `chat/`, `corpus/`, `analytics/`.
   - *Verify:* `npm run lint` and `npm run build` pass in `frontend/`; `python run.py --all` renders UI and answers a question.
6. **Step 6 — Add `config/*.yaml`, `AGENTS.md`, `.env.example`, and `docs/architecture/{current,target}.md`:**
   - Document current state, target architecture, and seed `docs/architecture/improvements/planned/` from `PLAN.md`.

---

## 8. Risks & Open Questions

- **Risk — `backend/Dockerfile` build context change:** Changing Compose/CI build context from `./backend` to `.` means `backend/.dockerignore` won't apply unless a root `.dockerignore` is added (critical so `data/`, `.venv/`, `frontend/node_modules/`, and `legacy/` aren't sent to the Docker daemon).
- **Risk — Active `backend/chroma_store` & `backend/sessions.db` during Step 2:** Moving runtime files while `uvicorn` is stopped is safe, but `backend/companies.json` is still needed until the SQLite `finbot.db` registry lands (Friday milestone). Keep `companies.json` in `data/db/companies.json` temporarily during Step 2 if SQLite isn't built yet.
- **Open Question 1:** Keep `run.py` at the repo root (easiest to type: `python run.py --all`) or move it under `scripts/run.py`?
- **Open Question 2:** Should `sessions.db` eventually merge into `data/db/finbot.db` (one SQLite file for everything) or stay a separate `data/db/sessions.db`?
- **Open Question 3:** Add a root `.dockerignore` when switching `backend/Dockerfile` to repo-root context? (Recommended: yes.)
