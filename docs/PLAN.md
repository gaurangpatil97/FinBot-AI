# FinBot v2 — Revamp Plan

Dec 3, 2026 · @gaurang

## Status and how to use this doc

This is the working source of truth for the FinBot v2 revamp. **It is subject to change**: the plan was frozen for the build on 3 Dec, and any later change is made here first, logged in the decisions table, then made in code.

Rules for any AI coding agent (Antigravity, Codex, Claude) working from this doc:

- This doc wins over older docs, code comments and your own assumptions. The old README, AUDIT\_REPORT.md and PROJECT\_STATE.md are superseded.
- Do only the task you are given. If the task conflicts with this doc, stop and say so instead of improvising.
- Never put company-specific names, tickers, filenames, page numbers, years or speaker names in application code.
- Never fabricate data: no hardcoded fallback values, no zeros for missing numbers, no manually inserted facts or chunks.
- Items marked Out or Later are not built unless this doc changes.
- Every task ends with a check that can be run (a test or a script) and a short report: files changed, how it was verified, what was not done.

## Goal and target

FinBot v2 lets a Chartered Accountant upload an Indian listed company's documents, ask questions, and get correct numbers and answers cited to a page or cell. It must work on a company it has never seen, with no code changes.

Typical questions: revenue and PAT trends, margins, leverage, cash conversion, what management said about demand or guidance, key risks.

What a credible portfolio RAG project needs to do in December 2026:

1. A new company works without code changes, within the supported inputs.
2. Every number keeps its period, unit, scale, reporting basis and source location. Calculations are reproducible.
3. Answers cite evidence the user can check, and say so when evidence is missing or conflicting.
4. A reproducible held-out evaluation measures extraction, retrieval, numeric accuracy and citations separately.

**Sunday milestone** (Dec 6, 2026): verified answers for a declared set of metrics on an unseen company's documents, through one complete flow: upload → inspect extraction → store facts → retrieve → calculate → answer with citations. The declared line items are the extraction target; the 15–20 frozen CA questions are the delivery gate. Unsupported questions get a clear answer that the capability is missing.

Effort: the full target is roughly 80–120 hours from the current code. Sunday allows about 40 hours, so this milestone is a narrower first release.

What this produces for the resume and post: measured extraction and retrieval experiments, a held-out benchmark with strict and lenient scores, and a demo.

## Where the code stands today

The v1 code (tag `pre-revamp-checkpoint`, commit `e276d42`) only works for Astral and Craftsman. An independent audit on 2 Dec found about 90 issues; most come from six root causes.

| Root cause | What it breaks | Audit IDs |
| --- | --- | --- |
| Numbers stored as text chunks, regex-parsed back | Wrong values (`1,234.56` → `1`, brackets lose the minus, units dropped), 9 hardcoded formulas, computed answer discarded | D01–D07, D11, B01–B05, B07, B09 |
| No ingestion job or version model | Failures marked ready, same-name uploads overwrite, races on `companies.json`, re-ingest deletes old data first | D13–D22 |
| Company and period knowledge hardcoded | PDF filename maps, Excel only via sheet "Data Sheet", concall speaker names, Craftsman-only UI and ticker, image filter on FY2022/FY2023 | G02, G07, G09, A04, A06, G12, A22, A24 |
| Fixed pipeline instead of a plan | Calc fast-path skips decomposition, sub-questions share one route and year, period filters silently relaxed, no relevance threshold | A01–A11 |
| Evaluation not trustworthy | Craftsman scored against Astral reference answers, ground-truth table chunks in the index, scores don't reproduce, README shows lenient as "correctness" | E01–E13 |
| Security and deployment gaps | No auth, path traversal via `company_slug`, markup injection in PDF export, Grafana `admin/admin`, localhost-only config | T01–T18 |

The UI upload flow is also broken: a hidden `FY24` default corrupts multi-year Excel files (G01), Save & Close never uploads (G11), the Images zone returns HTTP 400 (G06), and upload and dashboard build different company IDs (G10).

Do not quote the old benchmark numbers (77/70 lenient, 53/45 strict) anywhere. The full audit table is kept outside the repo.

## Sunday scope

The Sunday milestone is PDF-first: annual reports and concalls are the core input, a declared set of line items from the three primary statements is extracted from the PDFs into a fact store, and the Screener export serves as a structured source and a reconciliation check, not ground truth.

**In (must ship by Sunday)**

- Verified backup, cleanup, uv environment with Docker and CI aligned
- CA question list, extraction fixtures, data contract
- One SQLite database for the registry and facts; staged, idempotent ingestion with real statuses
- Text ingestion of annual reports and concall transcripts with page citations; metadata read from content, user can correct it
- Extraction of the declared line items (see Data contract) from the consolidated primary statements in annual report PDFs into the fact store, choosing between pdfplumber and Docling by measured accuracy
- Screener Excel adapter for the validated template, as a structured source and a reconciliation check
- Dense retrieval baseline (bge-large on GPU) and a labelled retrieval set
- Typed query dispatcher: metric lookup, growth, margins, ratios and text questions, with explicit missing-data answers
- Existing UI wired to the new flow: companies loaded dynamically, working upload with preview, citations
- Minimum security: slug validation, safe paths, upload size and type limits, escaped text in PDF export; the demo runs locally or behind server-side auth, with no secret in frontend code
- Held-out company (Polycab) run from an empty index, README rewrite, demo

**Stretch (only after the full upload-to-answer path passes)**

- Standalone-basis statement extraction
- BM25 hybrid retrieval, if the retrieval set shows exact-term misses
- Local reranker, if the right evidence is retrieved but ranked low

**Out until after Sunday**

- Vision and chart understanding, including its model comparison and cache
- PDF tables beyond the three primary statements (notes to accounts, segments)
- OCR for scanned PDFs (rejected with a clear reason)
- Other Excel layouts, CSV, XLS, XBRL, exchange filings, investor presentations
- LLM planner or agent loop, LangGraph
- New charts, risk flags, PDF export polish, sessions DB migration, full multi-tenant auth
- Data analysis agent integration

## Data contract

v2 accepts three document types. Anything else is rejected with a clear reason, never ingested as guessed facts.

| Input | Status | Used for | Rules |
| --- | --- | --- | --- |
| Annual report PDF with a text layer | Accepted | Narrative answers; primary statements become facts | Fiscal year read from the content (cover, page headers); user can override; filenames never decide facts |
| Concall transcript PDF with a text layer | Accepted | Management commentary, guidance, demand outlook | Speakers and roles read from the transcript itself; management statements kept distinct from audited facts; quarter and FY read from content |
| Screener Excel export, validated template | Accepted | Annual P&L, balance sheet and cash flow facts; reconciliation check for PDF extraction | Layout validated before ingest; annual data only (quarters later); basis recorded |
| Scanned PDF (no text layer) | Rejected now | — | Message: OCR not supported yet |
| Other Excel layouts, CSV, XLS | Rejected now | — | Message: layout not supported; adapters later |
| Images, investor presentations, XBRL, exchange filings | Later | — | — |

Rules for facts:

- Each fact stores: company ID, raw label, canonical metric (may be empty), period (FY end date and label), period type, value at full precision, measure type (monetary, per-share, percentage or count), currency and scale stored per fact (so row-level exceptions such as EPS in ₹ per share are kept), reporting basis, source document ID, hash and publication date (separate from upload time), page or sheet and cell, extraction method, document version.
- Declared line items for Sunday (consolidated basis, every year column in the statement). Other rows are stored with their raw label but not treated as verified.
  - P&L: revenue from operations, other income, total income, cost of materials consumed, employee benefits expense, finance costs, depreciation and amortisation, total expenses, profit before tax, tax expense, profit for the year, basic EPS
  - Balance sheet: total equity, non-current borrowings, current borrowings, inventories, trade receivables, cash and cash equivalents, total current assets, total current liabilities, total assets
  - Cash flow: net cash from operating, investing and financing activities; purchase of property, plant and equipment
- A fact's period comes from its column, not the document: an FY25 report holds both FY25 and FY24 values.
- Conflicts: precedence applies only among eligible facts with matching metric, period, basis and unit. Among those, the document with the latest publication date wins (restated comparatives supersede older reports), and PDF wins over Screener. Unresolved conflicts are flagged and shown in the answer, never silently picked. Original documents and every fact's provenance are always kept.
- A fact is eligible for answers only when its unit, scale, measure type and basis are known, its value parsed cleanly, and its statement column passes the totals checks. Ineligible facts are stored but never used; an answer that needs one says why it can't be given.
- Missing stays missing (null), never 0.
- Metric mapping lives in a reviewed alias file (YAML). Similarity may suggest a mapping, never approve it. The raw label is always kept.
- Numbers quoted in narrative text (guidance, management targets) can appear in answers only as attributed, cited statements, never as facts used in calculations.
- Before committing, upload returns a preview: company, periods, basis, units, extracted rows, skipped and failed counts.

Test companies:

- Development: Astral Ltd (FY22–FY25 annual reports, concalls and Screener export already in uploads).
- Second development layout: Craftsman Automation, so extraction is built against two different report layouts.
- Held-out: Polycab India — FY25 annual report, Q4 FY25 concall transcript, consolidated Screener export. Its questions and reference answers are written from its documents only after the implementation and question categories are frozen. Its results are never used for tuning; if they are, the results must say so.

The contract is driven by a list of 15–20 real CA questions, still to be written.

## Target architecture

Financial figures and narrative text take separate paths. Lookups and calculations use only validated facts in SQLite; text lives in a rebuildable search index for narrative answers. A number quoted in narrative text, such as management guidance, can appear in an answer only as an attributed, cited statement.

&#91;embedded content: FinBot v2 architecture · ingestion and answering\]

Uploads are checked, previewed and published as a new version. Financial lookups and calculated results come from the fact store; numbers from narrative are quoted as cited statements; text comes from the index with page citations.

### Storage

- `finbot.db` (SQLite): companies, documents (immutable file, hash, version, status), ingestion jobs, facts. One database so registry and facts share transactions. Replaces `companies.json`.
- Original files stored unchanged under generated document IDs, never under the uploaded filename.
- Chroma text index is rebuildable from the documents and is never the source of truth.

### Ingestion (staged)

1. Upload: check file type by content, size and page limits; generate IDs; safe path.
2. Detect: document type, company, fiscal year or quarter, unit and basis, from the content.
3. Extract: text by page; primary statement pages into tables; Screener Excel into facts.
4. Preview: return the extraction summary; the user confirms or corrects metadata.
5. Publish: write facts (one SQLite transaction) and chunks (Chroma) tagged with a new staged version ID, then switch the document's active version in SQLite. Lookups and retrieval only use active versions; obsolete search entries are removed afterwards, while original documents, facts and provenance are kept. SQLite and Chroma share no transaction, so the active-version switch is what keeps them consistent.
6. Status per document: pending, processing, ready, partial or failed, with counts and reasons.

### Primary statement extraction

- Find statement pages by their headings (for example "Consolidated Balance Sheet as at", "Consolidated Statement of Profit and Loss"). No hardcoded page numbers. A statement can span pages and repeat its header; pages are joined before parsing.
- Extract tables with pdfplumber and Docling; keep whichever is more accurate on hand-checked cells.
- Map rows to Schedule III (balance sheet, P&L) and Ind AS 7 (cash flow) line items through the alias file, keeping nested subtotals and the raw label.
- Read the statement's default unit (₹ in crores, lakhs or millions) and basis from the page, then apply row-level exceptions such as EPS in ₹ per share, percentages and counts. Parse Indian number formats: commas, brackets as negatives, dashes as empty.
- Each year column becomes its own period; a fact takes its column's period, not the report's year.
- Totals checks (total assets = total equity and liabilities; subtotals add up) are a self-check: a failure marks the statement partial, but a pass does not prove every row is right.
- A failure traced to one row makes that fact ineligible. A failed total that can't be traced to a row quarantines that statement column: all its facts become ineligible.

### Retrieval

- Chunk text by page and section, keeping headings. Metadata: company, document, type, FY, quarter, page.
- bge-large-en-v1.5 on CUDA. Company and period filters are strict and never silently relaxed.
- Below a minimum relevance score, the answer is "insufficient evidence", not a guess.
- Hybrid search and reranking are added only if experiments show the need.

### Query handling

- Natural language becomes a request: gpt-4.1-mini returns structured output matching a pydantic schema (question type: metric lookup, calculation, text, mixed or unsupported; metrics; periods; basis).
- The request is validated against the metric registry and the periods actually in the fact store. Invalid or ambiguous requests get a clear "unsupported" or a clarifying question, never a guess. A keyword fallback runs if the LLM call fails.
- Mixed questions split into sub-tasks, each with its own periods and sources.
- Financial lookups and calculations use only validated facts. Formulas are tested Python functions; YAML holds only aliases and conventions (for example ROE on average equity).
- The computed result goes into the answer as-is; the LLM writes the narrative only.
- Missing data and undefined results (division by zero) come back as explicit statuses.

### Answers and citations

- Each claim cites its evidence: document and page, or sheet and cell, for every number used.
- Retrieved text is treated as untrusted evidence, never as instructions.
- The LLM provider is set in one config file: OpenAI gpt-4.1-mini now, Ollama possible later.

## Evaluation and experiments

Three checks are measured and reported separately, never merged into one score.

| Check | What it proves | How | Size |
| --- | --- | --- | --- |
| Extraction | Values, signs, periods, units, basis and source locations are right | Ground truth: hand-checked original PDF cells for the declared line items. Screener reconciliation is secondary, and differences are reviewed by hand. Coverage (declared items found) and correctness (items right) are reported separately; a wrong unit or basis counts as wrong | Astral and Craftsman, consolidated, every year column, plus regression fixtures |
| Retrieval | The right evidence is found and ranked high | Questions labelled by document and page, never by chunk ID; recall@k, MRR, and all-evidence recall for multi-part questions | About 20 questions across Astral and Craftsman |
| Held-out benchmark | The system generalizes | Polycab from an empty index, no manual facts, in two runs: PDF-only, then PDF + Screener. Numeric correctness, citation support, abstention; strict and lenient labelled separately | About 15 Polycab questions, including unsupported ones |

Regression tests (pytest), from bugs the audit reproduced: multi-year Excel year overwrite, comma, bracket and unit parsing, missing values never becoming zero, cross-year growth, path traversal.

Experiment rules:

1. Baseline first: dense retrieval, default chunking.
2. One change per run. Order: statement extraction method (pdfplumber vs Docling), then chunking, then hybrid, then reranker.
3. Time-box each experiment to about an hour, keep the winner, move on.
4. Append every run to `experiments/LOG.md`: date, change, metrics, decision.
5. Every run records the commit, config, model versions, document hashes and timestamp.
6. Questions and reference answers are written by hand from the source documents, never from system output. For Polycab, they are written after the implementation and question categories are frozen.

## Execution plan

Four days, each ending with a check run by hand; agent work isn't done until that check passes. Implementation goes through Antigravity, independent verification through Codex, and terminal-only tasks are run by hand.

### Thursday 3 Dec — prepare and decide the data

- [ ] Verified backup: stop services, copy to Desktop, confirm `.env`, `chroma_store`, uploads, `sessions.db`, `companies.json` are in the copy
- [ ] Push tag `pre-revamp-checkpoint`; create branch `v2-revamp`
- [ ] Cleanup as its own commit: scratch files, legacy benchmarks, `tests/questions`, dead code
- [ ] uv: `pyproject.toml` and `uv.lock`, add `openpyxl`, install with `uv sync --locked`; update Dockerfile and CI in the same change
- [ ] Download Polycab documents; write its questions and reference answers only after the implementation and question categories are frozen
- [ ] Write and freeze the 15–20 CA questions, each with the evidence it needs and its acceptance criteria (the delivery gate); finalise the data contract
- [ ] Extraction fixtures and regression tests for the reproduced bugs
- [ ] Statement page locator; pdfplumber vs Docling on Astral FY25's consolidated statement pages, compared against hand-checked PDF values for the declared line items

Done when: a clean environment installs from the lockfile, tests run, and the extraction comparison has numbers.

### Friday 4 Dec — data layer

- [ ] SQLite schema: companies, documents, jobs, facts
- [ ] Staged ingestion with preview and real statuses; files stored by document ID
- [ ] Statement extractor (the winner) into facts with unit, basis and page; totals checks
- [ ] Screener adapter into facts
- [ ] Annual report and concall text extraction with metadata from content; speakers from the transcript
- [ ] Remove every hardcoded company map

Done when: Astral and Craftsman ingest from an empty database; a coverage script shows facts per metric and period with units; extraction coverage and correctness for the declared items are reported; searching app code for `astral`, `craftsman` or `polycab` returns nothing.

**Checkpoint, Friday evening:** measured against the acceptance criteria frozen on Thursday. Report correct, incorrect, missing and blocked counts with their denominators, per declared item and per question. Only capabilities that pass are enabled; the rest answer "not supported yet". If PDF extraction fails the criteria, Sunday's numbers come from the Screener facts, and PDF extraction is reported as measured work in progress.

### Saturday 5 Dec — retrieval and answers

- [ ] Chroma rebuilt from documents; retrieval set labelled; dense baseline measured
- [ ] Time-boxed experiments: chunking first; hybrid and reranker only after the full upload-to-answer path passes and the baseline shows the gap
- [ ] Typed dispatcher and tested calculation functions over the fact store
- [ ] Answers with per-claim citations and explicit missing-data responses
- [ ] UI: companies loaded dynamically, fixed upload flow with preview, working citations
- [ ] Minimum security fixes

**Gate, Saturday:** no retrieval experiments until Astral questions pass end to end; a working path beats a tuned partial one.

Done when: Astral questions are answered end to end in the UI with citations that open the right source.

### Sunday 6 Dec — proof

- [ ] Upload Polycab into an empty index with no code changes
- [ ] Run the held-out benchmark twice (PDF-only, then PDF + Screener); report extraction, retrieval, numeric correctness, citations and abstention separately
- [ ] Rewrite the README: real numbers, supported inputs, limitations, experiment log; add an architecture doc
- [ ] Record the demo; fill resume bullets from real numbers only

Done when: the repo and demo are ready to post.

## Engineering rules

These apply to every change, by hand or by an agent.

- **No hardcoding.** No company names, tickers, filenames, page numbers, years, speaker names or metric values in app code. Metric aliases, ratio conventions and the Schedule III mapping live in versioned YAML files; formulas are tested Python functions.
- **One config file** for tunables: LLM provider and model, embedding model and device, chunk size and overlap, top-k, thresholds, paths. Environment variables only for secrets. Same pattern as Ultron.
- **No fabricated fallbacks.** Missing means null plus a reason; never 0, never sample values shown as real data.
- **Fail loudly.** Errors produce a failed or partial status, never "ready".
- **Environment.** uv only; lockfile committed; install with `uv sync --locked`; Docker and CI use the same setup.
- **Never run uvicorn with `--reload`** (ChromaDB race condition).
- **Frontend.** Run `npm run build` locally before Docker builds; lint must pass (remove `continue-on-error` from CI).
- **Tests.** Every fixed bug gets a regression test. Tests assert correct behaviour, never approve a substitution or fallback.
- **Git.** Work on `v2-revamp`; small commits per task; cleanup in its own commit; CI runs on pull requests.
- **Benchmark integrity.** No ground-truth content in the index; the held-out company stays held out; strict and lenient scores are always labelled.
- **Agent reports.** Every agent task ends with: files changed, how it was verified, what was not done.

## Decisions, open questions and later ideas

| Date | Decision | Why |
| --- | --- | --- |
| 3 Dec | Plan frozen for the build; the 15–20 CA questions with acceptance criteria are the delivery gate | Stop planning, start building; make Friday's decision objective |
| 3 Dec | Units, scale and measure type stored per fact; eligibility rules defined; untraceable total failures quarantine the column | A statement's scale doesn't apply to every row; known units don't prove a value is right |
| 3 Dec | Source precedence only among eligible, matching facts, by publication date | An unverified extraction must never override a validated source |
| 3 Dec | Sunday promise: verified answers for a declared set of line items on an unseen company's documents; consolidated basis first, standalone as stretch | Statements span pages and nest subtotals; full extraction is the biggest schedule risk |
| 3 Dec | Extraction ground truth is hand-checked PDF cells; Screener is a reconciliation check | Screener can differ through aggregation, restatement or rounding |
| 3 Dec | Craftsman kept as a second development layout; held-out runs reported PDF-only and PDF + Screener | One unseen company is limited evidence; Screener must not hide failed PDF extraction |
| 3 Dec | Scope checkpoint moved to Friday evening; hybrid and reranker only after the full path passes | Earlier decision, less wasted work |
| 3 Dec | Formulas are tested Python functions; YAML only for aliases and conventions | Putting a formula in YAML doesn't make it correct |
| 3 Dec | Narrative numbers such as guidance are allowed only as attributed, cited statements | Guidance questions must work without becoming facts |
| 3 Dec | Versioned publish with an active-version switch in SQLite | SQLite and Chroma share no transaction |
| 3 Dec | PDF-first milestone: primary statements from annual reports into the fact store | Proves layout generalization, not just one fixed template |
| 3 Dec | Held-out company is Polycab India | Unseen company with a different report layout |
| 3 Dec | One SQLite database for registry and facts; Chroma rebuildable | Shared transactions, simple to run |
| 3 Dec | Typed dispatcher instead of an LLM planner or agent loop for Sunday | Easier to verify and explain; agent loop later if needed |
| 3 Dec | Components are added only when experiments show the need | A practical, measured system rather than a list of techniques |
| 3 Dec | Vision deferred. When added: swappable backend, cache key = page hash + render settings + model version + prompt version | Keeps ingestion at ₹0 and avoids reusing stale descriptions |
| 3 Dec | Ingestion runs local (bge-large on the RTX 4060) at ₹0; query-time LLM stays gpt-4.1-mini, switchable in config | Budget |
| 2 Dec | Old benchmark and its scores retired | Wrong-company references and ground-truth chunks in the index |

Open questions:

- [ ] Default ratio conventions: average or closing balances for ROE and ROCE?
- [ ] Rounding tolerance for PDF vs Screener differences (absolute, or a percentage)?
- [ ] Does Polycab's Screener export match the validated template? Check on download.
- [ ] Demo access: local run plus recorded video, or a hosted demo behind server-side auth? No secret in frontend code either way.

Later ideas (after Sunday):

- Bring in parts of the data analysis agent, such as code execution over the fact store, for finance-specific analysis. The two projects stay separate.
- Notes-to-accounts tables, quarterly results, investor presentations, OCR, XBRL.
- Vision: test a local model (for example Qwen2.5-VL-7B) on 10 real pages for numeric accuracy, omissions, latency and peak VRAM.
- Hybrid search and reranker if not done Saturday, agent loop, per-query cost tracking, multi-tenant auth.
