# FinBot v2 — Final Restructure Plan (v2)

**Status:** Final — approved for execution  
**Inputs:** [`docs/PLAN.md`](../PLAN.md), [`docs/AUDIT_V1.md`](../AUDIT_V1.md), [`PROPOSAL_restructure.md`](PROPOSAL_restructure.md), and direct inspection of the live codebase  
**Execution rules:** Pure moves + import/path rewiring only (zero behavior changes); no parallel old/new implementations; no single-file folders nested inside single-file folders; non-move work (e.g., deleting `build_prompt_restored.py`, Docker environment changes) goes in separate commits.

---

## 0. Top-Level Rule: No Hardcoded Paths

- Repo root is always computed from code location (`Path(__file__).resolve()...`), never a literal like `D:\FinBot`.
- `DATA_DIR` = `os.getenv("FINBOT_DATA_DIR")` if set, else `<repo root>/data`.
- Every runtime path (`db`, `uploads`, `chroma`, `logs`, `tmp`, `cache`) derives from `DATA_DIR` in `backend/app/core/config.py`. No module builds its own path, and there is no separate `TMP_DIR` override.
- Stored data uses **relative paths only**: all 42 upload paths in `companies.json` (10 Windows + 32 `/app/...` paths) are rewritten to relative form (`uploads/<company>/<type>/<file>`) and resolved against `DATA_DIR` at read time via one helper.
- `run.py`'s `.venv` check is computed from `run.py`'s own location (`Path(__file__).resolve().parent / ".venv"`).
- **Hugging Face model cache** stays in its global default location (shared across projects to avoid re-downloading). `data/cache/` is for FinBot's own caches only.

---

## 1. Final Target Tree (Every File)

```text
FinBot/
├── AGENTS.md
├── README.md
├── run.py
├── config.yaml                          # Empty placeholder (tunables schema decided later)
├── pyproject.toml                       # Single Python dependency + pytest config (uv)
├── uv.lock
├── .python-version
├── .env                                 # Local secrets only (git-ignored)
├── .env.example                         # Committed template of secret env vars
├── .gitignore
├── .dockerignore                        # Root Docker build context exclusions (Step 6, deferred)
├── docker-compose.yml                   # Updated in Step 6 (deferred)
│
├── .github/
│   └── workflows/
│       └── ci.yml                       # Known broken until Step 6 (deferred)
│
├── mappings/                            # Versioned domain YAML (added in v2 data milestone)
│   └── .gitkeep
│
├── data/                                # ALL runtime state, git-ignored except .gitkeep
│   ├── .gitkeep
│   ├── db/
│   │   ├── companies.json               # Temporary until v2 finbot.db replaces it
│   │   └── sessions.db                  # Moved from backend/sessions.db (+ -wal/-shm/-journal)
│   ├── uploads/                         # Moved from backend/data/uploads/
│   ├── chroma/                          # Moved from backend/chroma_store/ (rebuildable)
│   ├── logs/                            # Moved from backend/logs/ (finbot.json)
│   ├── tmp/                             # Replaces backend/tmp_images/
│   └── cache/                           # FinBot-specific caches only (not HF cache)
│
├── backend/
│   ├── Dockerfile                       # Updated in Step 6 (deferred)
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                      # Moved from backend/main.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── routes/
│   │   │       ├── __init__.py
│   │   │       ├── companies.py
│   │   │       ├── query.py
│   │   │       ├── sessions.py
│   │   │       ├── upload.py
│   │   │       └── voice.py
│   │   ├── core/                        # Infrastructure only
│   │   │   ├── __init__.py
│   │   │   ├── config.py                # Moved from backend/config.py (single DATA_DIR + helper)
│   │   │   ├── logging.py               # Extracted 7-line loguru file sink from main.py
│   │   │   ├── metrics.py               # Moved from app/core/metrics.py
│   │   │   └── token_tracker.py         # Moved from app/core/token_tracker.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── schemas.py
│   │   ├── storage/                     # Renamed from app/db/
│   │   │   ├── __init__.py
│   │   │   ├── sessions_db.py
│   │   │   └── vector_store.py
│   │   └── pipeline/
│   │       ├── __init__.py
│   │       ├── ingestion/               # Flat (4 files)
│   │       │   ├── __init__.py
│   │       │   ├── ingestor.py
│   │       │   ├── pdf_processor.py     # Moved whole
│   │       │   ├── ingest_concall.py
│   │       │   └── chunker.py
│   │       ├── extraction/              # Excel now; PDF statement extractors in v2
│   │       │   ├── __init__.py
│   │       │   └── excel_processor.py
│   │       ├── embedding/               # Shared by ingestion and retrieval; no empty retrieval/ dir
│   │       │   ├── __init__.py
│   │       │   └── embedder.py          # Moved from app/core/embedder.py
│   │       ├── query/
│   │       │   ├── __init__.py
│   │       │   ├── router_agent.py
│   │       │   └── clarifier_agent.py
│   │       ├── calculation/
│   │       │   ├── __init__.py
│   │       │   ├── calculation_agent.py
│   │       │   └── chart_builder.py
│   │       └── answer/
│   │           ├── __init__.py
│   │           ├── build_prompt.py
│   │           ├── rag.py               # Moved whole
│   │           └── pdf_export.py        # Moved from backend/pdf_export.py
│   └── tests/                           # Mirrors app/
│       ├── __init__.py
│       └── pipeline/
│           ├── __init__.py
│           ├── query/
│           │   ├── __init__.py
│           │   ├── test_router_agent.py
│           │   └── test_clarifier_agent.py
│           └── calculation/
│               ├── __init__.py
│               ├── test_calculation_agent.py
│               └── test_chart_builder.py
│
├── frontend/
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── .gitignore
│   ├── .env.local
│   ├── README.md
│   ├── eslint.config.mjs
│   ├── next.config.ts
│   ├── package.json
│   ├── package-lock.json
│   ├── postcss.config.mjs
│   ├── tsconfig.json
│   ├── public/
│   │   ├── file.svg
│   │   ├── globe.svg
│   │   ├── next.svg
│   │   ├── vercel.svg
│   │   └── window.svg
│   ├── lib/
│   │   ├── api.ts
│   │   └── types.ts                     # Moved + renamed from app/components/finbot-types.ts
│   └── app/
│       ├── favicon.ico
│       ├── globals.css
│       ├── layout.tsx
│       ├── page.tsx
│       ├── context/
│       │   └── SessionContext.tsx
│       └── components/
│           ├── layout/
│           │   ├── FinbotDashboard.tsx
│           │   ├── Sidebar.tsx
│           │   ├── CompanyCard.tsx
│           │   └── SessionsRail.tsx
│           ├── chat/
│           │   ├── ChatWindow.tsx
│           │   ├── InputBar.tsx
│           │   └── CitationBadge.tsx
│           ├── corpus/
│           │   ├── UploadModal.tsx
│           │   └── CorpusStatus.tsx
│           └── analytics/
│               ├── KPICards.tsx
│               └── ReportConfigModal.tsx
│
├── monitoring/
│   ├── docker-compose.monitoring.yml    # Updated in Step 6 (deferred)
│   ├── grafana/
│   │   ├── dashboards/finbot-dashboard.json
│   │   └── provisioning/
│   │       ├── dashboards/dashboard-provider.yml
│   │       └── datasources/datasource.yml
│   ├── loki/loki-config.yml
│   ├── prometheus/prometheus.yml
│   └── promtail/promtail-config.yml
│
├── benchmarks/
│   └── .gitkeep
│
├── experiments/
│   └── .gitkeep
│
├── legacy/
│   ├── README.md
│   └── v1/                              # Includes env-report-v1.md & requirements-freeze-v1.txt
│
└── docs/
    ├── PLAN.md
    ├── AUDIT_V1.md
    └── architecture/
        ├── PROPOSAL_restructure.md
        ├── PROPOSAL_restructure_v2.md
        ├── current.md                   # Written AFTER Steps 1–5
        ├── target.md                    # Written AFTER Steps 1–5
        └── improvements/
            ├── planned/.gitkeep
            └── completed/.gitkeep
```

---

## 2. Code-Verified Decisions & Path Audit

### 2.1 Whole-File Moves & Deletions
- **`rag.py` (641 lines) → `backend/app/pipeline/answer/rag.py` (moved whole):** `answer_query()` (lines 316–641) interleaves routing, retrieval, and synthesis; splitting it violates the pure-move rule and is unnecessary since it will be replaced in v2.
- **`pdf_processor.py` (210 lines) → `backend/app/pipeline/ingestion/pdf_processor.py` (moved whole):** `extract_pdf()` is 31 lines and vision is disabled/deferred; keep whole during the restructure.
- **`embedder.py` → `backend/app/pipeline/embedding/embedder.py`:** Shared by ingestion and retrieval; no empty `retrieval/` folder is created.
- **`build_prompt_restored.py`:** Confirmed 0 references in `backend/` and contains null bytes (`\x00`). **Delete in its own separate commit** before the moves.
- **`env-report-v1.md` and `requirements-freeze-v1.txt`:** Already moved into `legacy/v1/`.

### 2.2 `companies.json` Relative Paths
- `backend/companies.json` has 42 file records: **10** Windows paths (`D:\FinBot\backend\data\uploads\...`) and **32** Docker paths (`/app/data/uploads/...`).
- During Step 1:
  1. Move `backend/companies.json` → `data/db/companies.json`.
  2. Rewrite all 42 `path` fields to relative form: `uploads/<company>/<type>/<file>` (forward slashes).
  3. Add one path-resolution helper in `app/core/config.py` (e.g., `resolve_data_path(rel_path: str) -> Path`) that resolves relative paths against `DATA_DIR` at read time (and safely handles any legacy prefix if encountered).

### 2.3 Every Module Currently Building Its Own Path
In `backend/app/core/config.py`:
```python
ROOT_DIR: Path = Path(__file__).resolve().parents[3]
DATA_DIR: Path = Path(os.getenv("FINBOT_DATA_DIR") or (ROOT_DIR / "data"))
```
All runtime paths derive from `DATA_DIR` (no separate `TMP_DIR` override):
- `COMPANIES_FILE = str(DATA_DIR / "db" / "companies.json")`
- `SESSIONS_DB_PATH = DATA_DIR / "db" / "sessions.db"`
- `BASE_UPLOAD_DIR = str(DATA_DIR / "uploads")`
- `EXCEL_FILE_PATH = str(DATA_DIR / "uploads")`
- `CHROMA_BASE_DIR = str(DATA_DIR / "chroma")`
- `LOG_DIR = DATA_DIR / "logs"`
- `TMP_DIR = str(DATA_DIR / "tmp")`
- `CACHE_DIR = DATA_DIR / "cache"`

| File & Line(s) | Current Hardcoded / Local Path | Rewire To |
| :--- | :--- | :--- |
| `backend/config.py:10` | `Path(__file__).resolve().parent.parent / ".env"` | `ROOT_DIR / ".env"` |
| `backend/config.py:15–28,36` | `BASE_DIR`, `chroma_store`, `data/uploads`, `TMP_DIR=""` | All derived from `DATA_DIR` |
| `backend/main.py:22–24` | `Path("logs").mkdir(...)` & `"logs/finbot.json"` | `settings.LOG_DIR.mkdir(parents=True, exist_ok=True)` & `str(settings.LOG_DIR / "finbot.json")` in `app/core/logging.py` |
| `backend/app/db/sessions_db.py:10` | `Path(__file__).parent.parent.parent / "sessions.db"` | `settings.SESSIONS_DB_PATH` |
| `backend/app/core/calculation_agent.py:272,479` | `str(settings.BASE_DIR / "chroma_store" / ...)` | `str(Path(settings.CHROMA_BASE_DIR) / ...)` (add `from pathlib import Path`) |
| `backend/app/core/chart_builder.py:16` | `str(settings.BASE_DIR / "chroma_store" / ...)` | `str(Path(settings.CHROMA_BASE_DIR) / ...)` (add `from pathlib import Path`) |

---

## 3. Complete Old Path → New Path Mapping

### Tracked Files (Root, CI, Docs, Monitoring, Legacy)

| Old Path | New Path | Action |
| :--- | :--- | :--- |
| `.github/workflows/ci.yml` | `.github/workflows/ci.yml` | keep (accepted broken until Step 6) |
| `.gitignore` | `.gitignore` | keep (update ignored `data/` & `.venv/` paths) |
| `README.md`, `docker-compose.yml`, `benchmarks/.gitkeep`, `docs/{PLAN,AUDIT_V1}.md`, `monitoring/**`, `legacy/**` | Same paths | keep (`docker-compose.yml` & `monitoring/docker-compose.monitoring.yml` updated in Step 6) |
| `pyproject.toml`, `uv.lock`, `.python-version`, `run.py`, `.env` | Same root paths | keep |
| *(new at root)* `AGENTS.md`, `config.yaml`, `.env.example`, `.dockerignore` | Same root paths | create (`AGENTS.md`, `config.yaml`, `.env.example` in Step 5; `.dockerignore` in Step 6) |

### Backend Files (`backend/`)

| Old Path | New Path | Action |
| :--- | :--- | :--- |
| `backend/Dockerfile` | `backend/Dockerfile` | keep (updated in Step 6) |
| `backend/requirements.txt`, `backend/requirements-dev.txt` | *(removed)* | **delete** (separate commit / Step 6 if needed by Docker) |
| `backend/app/core/build_prompt_restored.py` | *(removed)* | **delete** (separate commit before moves) |
| `backend/main.py` | `backend/app/main.py` | **move** (extract loguru sink to `app/core/logging.py`) |
| `backend/config.py` | `backend/app/core/config.py` | **move** |
| `backend/pdf_export.py` | `backend/app/pipeline/answer/pdf_export.py` | **move** |
| `backend/app/{__init__,api/**,models/**}.py` | Same paths | keep (rewire imports) |
| `backend/app/core/{__init__,metrics,token_tracker}.py` | Same paths | keep |
| `backend/app/db/{__init__,sessions_db,vector_store}.py` | `backend/app/storage/{__init__,sessions_db,vector_store}.py` | **move+rename** |
| `backend/app/core/{ingestor,pdf_processor,ingest_concall,chunker}.py` | `backend/app/pipeline/ingestion/*.py` | **move** |
| `backend/app/core/excel_processor.py` | `backend/app/pipeline/extraction/excel_processor.py` | **move** |
| `backend/app/core/embedder.py` | `backend/app/pipeline/embedding/embedder.py` | **move** |
| `backend/app/core/{router_agent,clarifier_agent}.py` | `backend/app/pipeline/query/*.py` | **move** |
| `backend/app/core/{calculation_agent,chart_builder}.py` | `backend/app/pipeline/calculation/*.py` | **move** |
| `backend/app/core/{build_prompt,rag}.py` | `backend/app/pipeline/answer/*.py` | **move** |
| `backend/tests/test_{router_agent,clarifier_agent}.py` | `backend/tests/pipeline/query/*.py` | **move** |
| `backend/tests/test_{calculation_agent,chart_builder}.py` | `backend/tests/pipeline/calculation/*.py` | **move** |

### Frontend Files (`frontend/`)

| Old Path | New Path | Action |
| :--- | :--- | :--- |
| `frontend/app/components/finbot-types.ts` | `frontend/lib/types.ts` | **move+rename** |
| `frontend/app/components/{FinbotDashboard,Sidebar,CompanyCard,SessionsRail}.tsx` | `frontend/app/components/layout/*.tsx` | **move** |
| `frontend/app/components/{ChatWindow,InputBar,CitationBadge}.tsx` | `frontend/app/components/chat/*.tsx` | **move** |
| `frontend/app/components/{UploadModal,CorpusStatus}.tsx` | `frontend/app/components/corpus/*.tsx` | **move** |
| `frontend/app/components/{KPICards,ReportConfigModal}.tsx` | `frontend/app/components/analytics/*.tsx` | **move** |
| All other `frontend/` files (`lib/api.ts`, `app/context/SessionContext.tsx`, `app/page.tsx`, etc.) | Same paths | keep (update callers to `@/` aliases) |

### Untracked Runtime Data Folders (Normal Filesystem Moves, Not `git mv`)

| Old Path | New Path | Notes |
| :--- | :--- | :--- |
| `backend/companies.json` | `data/db/companies.json` | Rewrite 42 paths to `uploads/<company>/<type>/<file>` |
| `backend/sessions.db` (+ `-wal`, `-shm`, `-journal`) | `data/db/sessions.db` (+ sidecars) | Move sidecars alongside DB |
| `backend/data/uploads/` | `data/uploads/` | Normal move |
| `backend/chroma_store/` | `data/chroma/` | Normal move |
| `backend/logs/` | `data/logs/` | Normal move |
| `backend/tmp_images/` | `data/tmp/` | Normal move / create empty `data/tmp/` |

---

## 4. Complete Rewiring Checklist

1. **All Python import forms (top-level and `from pkg import mod`):**
   - `from config import ...` / `import config` → `from app.core.config import ...`
   - `from pdf_export import ...` → `from app.pipeline.answer.pdf_export import ...`
   - `from app.db import sessions_db` and `from app.db.*` → `from app.storage import sessions_db` and `from app.storage.*`
   - `from app.core.{ingestor,pdf_processor,ingest_concall,chunker}` → `from app.pipeline.ingestion.*`
   - `from app.core.excel_processor` → `from app.pipeline.extraction.excel_processor`
   - `from app.core.embedder` → `from app.pipeline.embedding.embedder`
   - `from app.core.{router_agent,clarifier_agent}` → `from app.pipeline.query.*`
   - `from app.core.{calculation_agent,chart_builder}` → `from app.pipeline.calculation.*`
   - `from app.core.{build_prompt,rag}` → `from app.pipeline.answer.*`
   - `app.core.metrics` and `app.core.token_tracker` stay under `app.core`.
2. **Function-local / lazy imports:**
   - `ingestor.py:149`, `calculation_agent.py:592`, `rag.py:582`, `main.py:57,88`.
3. **String references & mock targets:**
   - `uvicorn.run("main:app", ...)` in `main.py` → `"app.main:app"`.
   - `run.py` uvicorn command `"main:app"` → `"app.main:app"`.
   - `@patch("app.core...")` / `monkeypatch` string targets in `backend/tests/**` → updated to `app.pipeline.*` / `app.storage.*`.
4. **Missing `Path` imports:**
   - Add `from pathlib import Path` in `calculation_agent.py` (for both lines 272 & 479) and `chart_builder.py` (for line 16) when replacing `settings.BASE_DIR` with `Path(settings.CHROMA_BASE_DIR)`.
5. **Frontend `@/` alias rewiring:**
   - Update all moved components AND their callers (`frontend/app/page.tsx`, `frontend/app/context/SessionContext.tsx`, `frontend/lib/api.ts`) to use `@/lib/types`, `@/lib/api`, `@/app/context/SessionContext`, and `@/app/components/{layout,chat,corpus,analytics}/...`.
6. **`pyproject.toml` pytest config:**
   - Set `[tool.pytest.ini_options]` with `pythonpath = ["backend"]` and `testpaths = ["backend/tests"]`.
7. **`.gitignore`:**
   - Ignore `.venv/`, `data/*` (with `!data/.gitkeep`), removing obsolete `backend/data/`, `backend/chroma_store/`, `backend/companies.json`, `backend/sessions.db`, `backend/logs/`.
8. **Step 6 (DEFERRED to Docker milestone — do not touch in Steps 1–5):**
   - `docker-compose.yml` (`context: .`, `dockerfile: backend/Dockerfile`, `./data:/app/data`, `FINBOT_DATA_DIR=/app/data`, promtail `./data/logs:/var/log/finbot:ro`).
   - `monitoring/docker-compose.monitoring.yml` (`../data/logs:/var/log/finbot:ro`).
   - `backend/Dockerfile` (`python:3.12-slim`, `uv sync --locked --no-dev`, `app.main:app`).
   - Root `.dockerignore` (exclude `.git/`, `.venv/`, `venv/`, `data/`, `legacy/`, `benchmarks/`, `experiments/`, `docs/`, `monitoring/`, `frontend/`, `.env`, `*.sqlite3`, `__pycache__/`, `.pytest_cache/`).
   - `.github/workflows/ci.yml` (accepted broken until Step 6; then switch to `uv sync --locked`, `uv run pytest`, PR trigger, root Docker context, blocking lint).

---

## 5. Execution Steps & Smoke Test

### Standard Verification After Every Step
1. **Smoke test:**
   - `run.py --all` starts cleanly (backend + frontend ready).
   - Ask a question → receives an answer.
   - Open an existing session → messages load.
   - KPI cards load.
   - Generate a chart.
   - Open the upload modal.
   - Stop all processes cleanly (Ctrl+C).
2. **`uv run pytest`:**
   - Run suite; list any known pre-existing failures separately from any new failures (do not fix test logic during move commits).

### Commit Sequence
- **Pre-step (separate commit):** Delete `backend/app/core/build_prompt_restored.py`.
- **Step 1:** Stop backend, frontend, ingestion, and any containers. Move untracked runtime data (`companies.json`, `sessions.db` + `-wal`/`-shm`/`-journal` sidecars, `uploads/`, `chroma_store/`, `logs/`, `tmp_images/`) into `data/` using normal filesystem moves; rewrite all 42 `companies.json` paths to `uploads/<company>/<type>/<file>`; update `.gitignore`; point `backend/config.py`, `main.py`, `sessions_db.py`, `calculation_agent.py`, `chart_builder.py` at `data/` via `DATA_DIR` + relative-path helper. Commit + smoke test.
- **Step 2:** `git mv` `backend/main.py` → `backend/app/main.py`, `backend/config.py` → `backend/app/core/config.py`; extract `backend/app/core/logging.py`; wire `DATA_DIR` (`ROOT_DIR` via `Path(__file__).resolve()`) and `run.py` (`app.main:app`); configure `[tool.pytest.ini_options]` in `pyproject.toml`. Commit + smoke test.
- **Step 3:** `git mv` `app/db/` → `app/storage/`, `app/core/*` + `pdf_export.py` → `app/pipeline/{ingestion,extraction,embedding,query,calculation,answer}/`, and `backend/tests/*` → `backend/tests/pipeline/{query,calculation}/`. Rewire all imports, lazy imports, `Path` imports, and `@patch` strings. Commit + smoke test + `uv run pytest`.
- **Step 4:** `git mv` `finbot-types.ts` → `frontend/lib/types.ts` and components → `layout/`, `chat/`, `corpus/`, `analytics/`; update all imports (including `page.tsx`, `SessionContext.tsx`) to `@/` aliases. Verify `npm run build` + commit + smoke test.
- **Step 5:** Add `AGENTS.md`, empty `config.yaml`, `mappings/.gitkeep`, `experiments/.gitkeep`, `.env.example`, and `docs/architecture/improvements/{planned,completed}/.gitkeep`. Commit + smoke test. *(Write `docs/architecture/current.md`, `target.md`, and diagrams after Steps 1–5 are complete.)*
- **Step 6 (DEFERRED to Docker milestone):** Update `backend/Dockerfile`, `docker-compose.yml`, `monitoring/docker-compose.monitoring.yml`, root `.dockerignore`, and `.github/workflows/ci.yml` together in their own commit(s).
