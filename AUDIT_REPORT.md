# FinBot Audit Report

## 1. BENCHMARK SET CONTAMINATION
**[SEVERITY: high]** — `benchmarks/questions/craftsman_specific_60.json` / `craftsman_100.json`
- **What's wrong**: Cross-contamination found in Craftsman-specific questions.
  - Question **C4**: "What is management's volume and margin guidance for the piping/core and adhesives divisions?" (Asks about Astral's core business, but expected answer contains Craftsman's Sunbeam/DR Axion guidance).
  - Question **C8**: "What updates did management provide regarding new acquisitions, overseas offices, or paints/adhesives expansion?" (Asks about Astral's paints/adhesives, but expected answer is about Craftsman's Fronberg Foundry).
- **Why it's wrong**: These questions were likely copy-pasted from Astral's set, and while the ground-truth answers were updated to Craftsman data, the question text was never modified to reflect Craftsman's business lines (powertrain, aluminium, stationary engines).
- **Expected behavior**: Update C4 and C8 question texts to correctly reference Craftsman's business units.

## 2. CALCULATION AGENT
**[SEVERITY: critical]** — `backend/app/core/calculation_agent.py:378`
- **What's wrong**: The AST evaluator (`_safe_eval_expression`) uses Python's `eval()` without any division-by-zero protection.
- **Why it's wrong**: If the denominator (e.g., `metric1` in revenue growth, or Sales in margin calculations) resolves to `0`, `eval` raises a `ZeroDivisionError`. This gets caught by `except Exception:` and silently returns `None`, causing the calculation to silently fail.
- **Expected behavior**: Implement a safe division wrapper or explicitly check for zero denominators before evaluation.

**[SEVERITY: high]** — `backend/app/core/calculation_agent.py:317`
- **What's wrong**: Unit handling is completely ignored in `find_partial_value()`. The regex `r"([-+]?\d*\.?\d+)\s*(?:Cr|cr|CR|M|B|L|lakh|mn|bn)?\b"` extracts the raw float but discards the magnitude.
- **Why it's wrong**: A value parsed from "1.5 Cr" becomes `1.5`, while a value parsed from absolute numbers becomes e.g., `15000000`. Mixing these in formulas yields completely incorrect ratios.
- **Expected behavior**: Parse the suffix (Cr, L, mn, bn) and multiply by the appropriate power of 10 to normalize all values to absolute units (or base crores).

## 3. PIPELINE ORDERING & ROUTING
**[SEVERITY: high]** — `backend/app/core/rag.py:347`
- **What's wrong**: The Calculation Agent runs *before* the Clarifier Agent and bypasses it entirely.
- **Why it's wrong**: `calc_result = try_calculation(question, company_slug)` is executed on the raw user query. If a user asks a complex multi-metric calculation question, the calculation agent matches keywords and intercepts it immediately. The `clarifier_agent` is never invoked, meaning its decomposed sub-queries are never generated or used for retrieval on complex calculation questions.
- **Expected behavior**: The Clarifier should decompose the query first, and the Calculation Agent should act upon the individual decomposed intents, or the router should orchestrate them sequentially.

**[SEVERITY: medium]** — `backend/app/core/rag.py:475` (and others)
- **What's wrong**: Missing metadata company scoping in fallback queries. 
- **Why it's wrong**: In the PDF fallback (and similar paths), `sub_chunks = query_collection(..., f"{company_slug}_pdf_text", ...)` is called without explicitly passing `company_slug` as a metadata filter. While the collection name includes the company slug, if the ChromaDB path contains mixed data or if collections are merged in the future, this will silently leak cross-company chunks.
- **Expected behavior**: Always pass `{"company": company_slug}` (or equivalent) in the `where` clause for Chroma queries, even in fallbacks.

## 4. SCORING & BENCHMARK SCRIPTS
**[SEVERITY: medium]** — `benchmarks/score_benchmark.py:282`
- **What's wrong**: The accuracy denominator uses `total_questions = len(results)`.
- **Why it's wrong**: If a benchmark run crashes midway or partially completes (e.g., outputs 40 out of 100 questions), the script calculates accuracy out of 40 instead of penalizing for the 60 missing questions. This artificially inflates success rates for incomplete runs.
- **Expected behavior**: Pass the total expected question count (e.g., 100) or calculate the denominator from the original dataset size, not the `results` list length.

## 5. REDUNDANCIES
**[SEVERITY: low]** — `backend/` and `benchmarks/` root
- **What's wrong**: Stale scratch scripts and duplicate logic.
- **Why it's wrong**: Files like `check_e1_e2.py`, `check_r1_r3.py`, `check_chroma_real.py`, and `extract_bak_answers.py` are polluting the repository. 
- **Expected behavior**: Move these to a `scratch/` or `scripts/` folder or delete them.

## 6. TESTS & CI
**[SEVERITY: high]** — `backend/tests/`
- **What's wrong**: Existing tests pass (42/42) despite the pipeline ordering bug.
- **Why it's wrong**: Tests like `test_calculation_agent.py` or `test_router_agent.py` are likely asserting the current buggy behavior (e.g., asserting that calculation bypasses clarifier, or mocking `try_calculation` to return success without testing clarifier integration).
- **Expected behavior**: When the pipeline order is fixed, these tests will break and need to be rewritten to assert that the clarifier runs first and orchestrates the calculation agent.

---

### Prioritized Fix Order (Original)
1. **Calculation Agent Zero-Division & Units (Area 2)**: Critical mathematical errors that render financial ratios incorrect. Fix AST evaluation and unit normalization.
2. **Pipeline Ordering (Area 3)**: Structural issue. Ensure clarifier runs before calculation, so complex queries retrieve correctly.
3. **Benchmark Contamination (Area 1)**: Fix C4 and C8 question texts in `craftsman_specific_60.json` to ensure clean evaluation baseline.
4. **Scoring Script Denominator (Area 4)**: Ensure accurate reporting of benchmark metrics.
5. **Tests & Redundancies (Areas 5 & 6)**: Clean up scratch scripts and update tests to reflect the new pipeline behavior.

---

## FOLLOW-UP AUDIT

### AREA A — BENCHMARK FILE INVENTORY & STRUCTURE

#### A.1 — File Inventory

| File | Path | Question Count | Used by `run_benchmark.py`? | Used by `score_benchmark.py`? | Purpose |
|------|------|----------------|-----------------------------|-----------------------------|---------|
| `agnostic_40.json` | `benchmarks/questions/agnostic_40.json` | 40 | **YES** (direct load, line 81) | Indirectly (via results JSON) | Company-agnostic questions, appended to every run |
| `astral_specific_60.json` | `benchmarks/questions/astral_specific_60.json` | 60 | **YES** (direct load, line 84, when `--company astral_ltd`) | Indirectly | Astral-specific questions |
| `craftsman_specific_60.json` | `benchmarks/questions/craftsman_specific_60.json` | 60 | **YES** (direct load, line 84, when `--company craftsman_automation_ltd`) | Indirectly | Craftsman-specific questions |
| `astral_100.json` | `benchmarks/questions/astral_100.json` | 100 (+2 separator rows) | **NO** — never referenced | **NO** | **ORPHAN** — stale combined snapshot |
| `craftsman_100.json` | `benchmarks/questions/craftsman_100.json` | 100 (+2 separator rows) | **NO** — never referenced | **NO** | **ORPHAN** — stale combined snapshot |
| `astral100test.json` | `astral100test.json` (repo root) | 48 (file is malformed, has 2 JSON arrays concatenated without separator — `json.load()` raises `JSONDecodeError`) | **NO** | **NO** | **ORPHAN** — malformed, unreachable |
| `craftsman100test.json` | `craftsman100test.json` (repo root) | 40 (similar malformation) | **NO** | **NO** | **ORPHAN** — malformed, unreachable |

**Key conclusion:** `run_benchmark.py` always loads `agnostic_40 + company_specific_60 = 100 questions`. The `_100.json` files and the root `*test.json` files are **never loaded by the pipeline** and exist as stale, out-of-sync snapshots.

**[SEVERITY: high]** — `astral100test.json:137` / `craftsman100test.json` (repo root)
- **What's wrong**: Both root-level test JSON files are malformed — they contain two separate JSON arrays concatenated with a bare newline (`]\n\n[`), not valid JSON. `json.load()` throws `JSONDecodeError: Extra data`.
- **Why it's wrong**: If any script or CI step attempts to read these files as JSON, it will crash. They cannot be used for scoring or manual analysis without a special parser.
- **Expected behavior**: Either repair the files (wrap in a containing array or remove the split) or delete them as they are orphaned from the pipeline.

---

#### A.2 — Schema Consistency

All five active files share an identical schema with keys: `id`, `question`, `expected_answer`, `expected_routing`, `expected_source`, `section`, `difficulty`. No missing required fields, no null answers confirmed across all 200 active questions.

**[SEVERITY: medium]** — `benchmarks/questions/agnostic_40.json` (all 40 questions)
- **What's wrong**: Every `expected_routing` value in `agnostic_40.json` is hardcoded to `astral_ltd_*` (e.g., `["astral_ltd_excel"]`, `["astral_ltd_concalls"]`). Every `expected_source` value references Astral files (e.g., `"Astral_Ltd.xlsx"`, `"AstralConcall25Q4.pdf"`).
- **Why it's wrong**: `run_benchmark.py` loads `agnostic_40.json` unchanged for **both** companies. When run for `craftsman_automation_ltd`, the 40 agnostic questions in the results file carry `expected_routing=["astral_ltd_excel"]` and `expected_source=["Astral_Ltd.xlsx"]`. `score_benchmark.py` patches `expected_routing` via string substitution (line 56–57: `str(x).replace("astral_ltd", company_slug)`) but does **not** patch `expected_source`. The `check_citation` function normalizes by stripping "astral", leaving just `".xlsx"` as the expected token, which cannot match `"craftsman_automation_ltd_excel"` (normalized to `"excel"`). Result: **citation accuracy for the Craftsman run is permanently 0% for all 40 agnostic questions** regardless of system quality.
- **Expected behavior**: `agnostic_40.json` should use a company-neutral placeholder (e.g., `["{{company_slug}}_excel"]`) that is expanded at runtime, OR the file should be duplicated per company with correct routing/source values — consistent with how `astral_100.json` and `craftsman_100.json` handle the same agnostic questions with company-specific routing already filled in.

**[SEVERITY: medium]** — `benchmarks/questions/astral_100.json` / `craftsman_100.json` (shared ID namespace)
- **What's wrong**: Both `astral_100.json` and `craftsman_100.json` use identical ID values (E1–E10, R1–R10, C1–C10, etc.) for all 100 questions — including the 40 agnostic ones. There is no company prefix distinguishing Astral's `E1` from Craftsman's `E1`.
- **Why it's wrong**: Any reporting, tracking, or debugging that references a question by ID is ambiguous without also specifying the company. If benchmark results are ever combined (e.g., cross-company regression tracking), ID collisions will silently corrupt record-keeping.
- **Expected behavior**: IDs should be namespaced (e.g., `A-E1` / `C-E1`) or the company is always required as co-key alongside `id`.

---

#### A.3 — `run_benchmark.py` vs `score_benchmark.py` load different files

**[SEVERITY: high]** — `benchmarks/run_benchmark.py:65–84` vs `benchmarks/score_benchmark.py:400–406`
- **What's wrong**: `run_benchmark.py` sends questions sourced from `agnostic_40.json + astral_specific_60.json` (or craftsman variant). `score_benchmark.py` scores from whatever `*_results.json` file exists in `runs/`. It does not re-load the original question file to cross-check counts. A run that accidentally used a modified or partial question file would be scored without any warning.
- **Why it's wrong**: If someone runs `run_benchmark.py` with a custom subset or modified file, `score_benchmark.py` will score it as if it were a full 100-question run, with the inflated denominator bug (original audit §4) compounding the error.
- **Expected behavior**: `score_benchmark.py` should embed the expected question count (100) or re-read the source question file and verify that `len(results) == len(source_questions)`, erroring on mismatch.

---

#### A.4 — Orphan Questions in `_100.json` Files

**[SEVERITY: medium]** — `benchmarks/questions/astral_100.json` IDs C4, C5, C8 / `benchmarks/questions/craftsman_100.json` IDs C4, C5, C8
- **What's wrong**: Three questions in each `_100.json` file are absent from both `agnostic_40.json` and the company-specific `_60.json` file: IDs C4, C5, C8. Their question texts are identical between astral and craftsman variants:
  - C4: *"What is management's volume and margin guidance for the piping/core and adhesives divisions?"*
  - C5: *"What was the impact of raw material/polymer price volatility, and what inventory loss/gain was reported?"*
  - C8: *"What updates did management provide regarding new acquisitions, overseas offices, or paints/adhesives expansion?"*
- **Why it's wrong**: These 3 questions were in a prior version of the question sets and have been removed from the component files (`agnostic_40` and `specific_60`) but not removed from the `_100` snapshots. The `_100` files are therefore **not reconstructable** from their components (`agnostic_40 + specific_60 ≠ _100`). Since the pipeline uses the component files, these 3 questions are **never evaluated**.
- **Expected behavior**: Either add C4, C5, C8 back to the appropriate component files (with correct company-specific text/answers), or remove them from the `_100.json` files and update the snapshot.

---

### AREA B — FULL BIDIRECTIONAL CONTAMINATION SWEEP (pipeline-active files)

All 100 questions from each pipeline-active set (`agnostic_40 + astral_specific_60` for Astral; `agnostic_40 + craftsman_specific_60` for Craftsman) were checked.

#### B.1 — Craftsman keywords in Astral set: **NONE FOUND**
No question text or expected answer in the Astral pipeline set contains Craftsman-specific terms (powertrain, Sunbeam, DR Axion, Fronberg, Srinivasan Ravi, M&HCV, aluminium die casting, etc.).

#### B.2 — Astral keywords in Craftsman set (`craftsman_specific_60.json`)

**[SEVERITY: critical]** — `benchmarks/questions/craftsman_100.json:C4` (same question in `craftsman_specific_60.json` — **confirmed absent from `craftsman_specific_60.json`; only in `craftsman_100.json`**)

Correcting the previous audit: C4 and C8 exist only in `craftsman_100.json` (the orphan file), **not** in `craftsman_specific_60.json`. The pipeline-active craftsman set (`agnostic_40 + craftsman_specific_60`) does **not** contain these contaminated questions. However, the contaminated questions **do** persist in the `craftsman_100.json` orphan file with Astral question text but Craftsman answers (confirmed: C4 question references "piping/core and adhesives divisions" — Astral's business; C8 references "paints/adhesives expansion" — Astral's business).

**[SEVERITY: high]** — `benchmarks/questions/craftsman_100.json:C5`
- **What's wrong**: C5 question text — *"What was the impact of raw material/polymer price volatility, and what inventory loss/gain was reported?"* — uses the term "polymer price volatility," which is specific to PVC/polymer raw materials used by Astral (a pipes/polymer company). The Craftsman C5 answer discusses aluminium commodity prices, not polymers.
- **Why it's wrong**: The question text frames polymer volatility as the topic, but Craftsman does not use polymers as a primary raw material. The question signals Astral context; the answer supplies Craftsman context.
- **Expected behavior**: Craftsman C5 question text should reference "aluminium/metal commodity price volatility."

#### B.3 — Numeric plausibility spot-check (15 questions per set)

Verified order-of-magnitude for 15 Astral questions with specific numeric answers. Astral FY26 revenue is ~₹6,568 Cr; all numeric answers in E1–E10 and R1–R5 are in the ₹100–7,000 Cr range. No suspicious cross-company numeric contamination detected in Astral-specific questions. Craftsman FY25 revenue is ~₹5,000 Cr (standalone); Craftsman-specific numeric answers are in the ₹500–7,000 Cr range. No numeric cross-contamination detected in the pipeline-active craftsman-specific set.

---

### AREA C — FORMULA REGISTRY REVIEW

Full registry as read from `backend/app/core/calculation_agent.py` lines 13–96:

| Formula Name | Code Expression | Standard Definition | Verdict |
|---|---|---|---|
| `debt to equity` | `Borrowings / Networth` | Total Debt / Shareholders' Equity | **CORRECT** (Borrowings = debt; Networth = equity) |
| `cash conversion` | `Cash from Operating Activity / Net profit` | Operating Cash Flow / Net Income | **CORRECT** |
| `interest coverage` | `(EBITDA - Depreciation) / Interest` | EBIT / Interest Expense | **CORRECT** (EBITDA − D&A = EBIT) |
| `revenue growth` | `((metric2 - metric1) / metric1) * 100` where both metrics are `Sales` fetched for `years[0]` and `years[1]` | `(Current − Prior) / Prior × 100` | **CORRECT for 2-year comparison, WRONG for 3+ years** — see note below |
| `net profit margin` | `(Net profit / Sales) * 100` | Net Income / Revenue × 100 | **CORRECT** |
| `roe` | `(Net profit / Networth) * 100` | Net Income / **Average** Shareholders' Equity × 100 | **WRONG** — uses period-end Networth, not average of opening and closing equity |
| `return on equity` | `(Net profit / Networth) * 100` | Same as `roe` | **WRONG** — same issue; also exact duplicate of `roe` |
| `ebitda margin` | `(EBITDA / Sales) * 100` | EBITDA / Revenue × 100 | **CORRECT** |
| `operating profit margin` | `((EBITDA - Depreciation) / Sales) * 100` | EBIT / Revenue × 100 | **CORRECT** (computes EBIT margin, consistent with standard "operating profit margin" = EBIT margin) |

**Notable missing formulas:** No ROCE, current ratio, quick ratio, gross margin, asset turnover, or EPS formula exists in the registry. These are commonly requested by CAs and will fall through to the LLM path (`parse_computation_intent`) which has no validation.

---

**[SEVERITY: high]** — `backend/app/core/calculation_agent.py:59–76`
- **What's wrong**: `roe` and `return on equity` are **two separate registry entries with identical formulas, identical metrics, and cross-referencing aliases**. `HARDCODED_FORMULA_ALIASES["roe"]` includes `"return on equity"`; `HARDCODED_FORMULA_ALIASES["return on equity"]` includes `"roe"`. Because `_match_hardcoded_formula` iterates `HARDCODED_FORMULAS` in insertion order and `roe` is inserted before `return on equity`, both query phrasings always hit the `roe` entry. The `return on equity` entry is **dead code** — it is never reached.
- **Why it's wrong**: Dead registry entry wastes processing time and creates confusion for developers who may modify the `return on equity` entry believing it has effect. It also means any future divergence between the two entries (e.g., one gets fixed for average equity) would silently be ignored.
- **Expected behavior**: Remove the `return on equity` duplicate entry. Keep only `roe` and add `"return on equity"` as an alias in its alias list.

**[SEVERITY: high]** — `backend/app/core/calculation_agent.py:59–66` (ROE formula)
- **What's wrong**: ROE formula uses period-end `Networth` as denominator: `(Net profit / Networth) * 100`. Standard financial practice requires **average** shareholders' equity: `(Opening Networth + Closing Networth) / 2`.
- **Why it's wrong**: Using only ending equity overstates ROE in years with equity growth (shares issued, profits retained) and understates it in years with equity contraction. For a growing company like Astral (FY22→FY26 Networth expanding), the reported ROE will be systematically lower than the SEBI/CFA-standard figure.
- **Expected behavior**: Fetch Networth for both the current and prior year, compute the average, and use that as the denominator.

**[SEVERITY: medium]** — `backend/app/core/calculation_agent.py:42–48` (revenue growth, multi-year)
- **What's wrong**: The `revenue growth` formula uses `years[:2]` to build `metric_year_pairs` (via `compute_answer` line 393: `metric_year_pairs = [(metrics[0], year) for year in years[:2]]`). If a question provides 3+ years (e.g., "revenue growth from FY22 to FY25"), only `years[0]` and `years[1]` are used — yielding a single-period growth rate, not CAGR or year-by-year growth.
- **Why it's wrong**: A question asking for "revenue growth over 3 years" receives a one-year growth calculation silently. There is no error or warning.
- **Expected behavior**: If `len(years) > 2`, fall back to the RAG/clarifier path or compute CAGR `((metric_year_n / metric_year_1)^(1/(n-1)) - 1) * 100`.

**[SEVERITY: medium]** — `backend/app/core/calculation_agent.py:32–41` (interest coverage metric mapping)
- **What's wrong**: The interest coverage formula fetches `EBITDA` as `metric1` and `Depreciation` as `metric3`, then computes `(metric1 - metric3) / metric2`. However, in Indian Screener/financial data exports, EBITDA is often **not a directly stored line item** — it is derived. The registry assumes a field named literally `"EBITDA"` exists in the `profit_loss` sheet. If the source data stores only `PBT`, `Interest`, and `Depreciation`, the `fetch_metric("EBITDA", ...)` call will silently return `None`, and `try_calculation` returns `None` (RAG fallback). No warning is raised about the missing derived field.
- **Why it's wrong**: Silent fallback to RAG for a named formula looks like a retrieval problem rather than a data-schema mismatch. Users and developers cannot distinguish "calculation ran but got wrong answer" from "calculation not attempted."
- **Expected behavior**: If a required metric (`EBITDA`) is not a direct field in the database, the registry definition should include derivation logic (e.g., `EBITDA = PBT + Interest + Depreciation`) or log an explicit warning distinguishing a missing derived field from a missing stored field.

---

### AREA D — VERIFICATION OF PREVIOUS AUDIT CLAIMS

#### D.1 — `eval()` Claim Correction

**[SEVERITY: medium]** (correction of previous audit's [SEVERITY: critical]) — `backend/app/core/calculation_agent.py:369–380`

The previous audit stated: *"The AST evaluator uses Python's `eval()` without any division-by-zero protection."*

**This is partially incorrect.** The exact code at lines 369–380 is:

```python
try:
    tree = ast.parse(expression, mode="eval")
    for node in ast.walk(tree):
        if not isinstance(node, allowed_nodes):
            return None
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in allowed_functions:
                return None
    compiled = compile(tree, "<calculation_agent>", "eval")
    return float(eval(compiled, {"__builtins__": {}}, {**allowed_functions, **variables}))
except Exception:
    return None
```

**Facts:**
1. This is **NOT raw `eval()`** — it parses the expression into an AST first, validates every node against a whitelist of 14 allowed node types, then calls `eval()` on the pre-validated, compiled tree with `__builtins__` disabled. It is an AST-sandboxed evaluator, not raw eval.
2. **Division by zero IS handled** — `ZeroDivisionError` is a subclass of `Exception` and is caught by the `except Exception: return None` on line 379. The function returns `None` silently, which propagates up to `compute_answer` → `try_calculation` → RAG fallback. The behavior is correct but opaque (no log message emitted on division by zero).
3. **Remaining real concern:** The silent `None` return on division by zero has no associated log warning, so if a formula's denominator is zero in production, the user sees a RAG-fallback answer with no indication that a calculation was attempted and failed due to a zero value.

**Expected behavior:** Emit an explicit `logger.warning(f"[CalcAgent] Division by zero in formula {expression}")` before returning `None`, so operators can trace the failure mode.

---

#### D.2 — Pipeline Ordering Verification (Confirmed with nuance)

The previous audit's pipeline ordering finding is **confirmed but needs clarification on severity**.

Exact control flow in `answer_query` (`rag.py:316–405`):

```
1. is_valid_financial_query(question)   # guardrail
2. route_question(question)             # Step 1 (router)
3. try_calculation(question)            # Step 2 — BEFORE clarifier
   └── _match_hardcoded_formula()       # keyword alias scan
       └── if match: return formula intent immediately
   └── else: is_computation_question()  # LLM classification
   └── else: parse_computation_intent() # LLM intent parse
   └── compute_answer(intent)           # fetches from ChromaDB
   └── if success: return QueryResponse # EARLY RETURN, skips steps 3-7
4. decompose_query(question)            # Step 3 — clarifier (only reached if calc fails)
5. query_collection(...)                # Step 4 — retrieval
6. build_prompt(...)                    # Step 5
7. openai.chat(...)                     # Step 6
8. return QueryResponse
```

**Confirmed behavior for "Compare EBITDA margin and net margin for FY24 vs FY25":**
- `_match_hardcoded_formula()` scans question text, finds `"ebitda margin"` in the alias list for key `"ebitda margin"`, and returns the single-metric `(EBITDA / Sales) * 100` formula.
- The question also contains "net margin" but the alias list for `"net profit margin"` is `["net profit margin", "npm"]` — `"net margin"` does NOT appear, so the second metric is not matched.
- `try_calculation` returns a result for EBITDA margin only. The function hits the early `return QueryResponse` at line 394-402.
- `decompose_query` is **never called**. The clarifier never runs.
- **The multi-metric comparison question receives a partial answer (EBITDA margin only) with no indication that net margin was requested and dropped.**

This is **not a harmless fast-path** — it produces a factually incomplete answer for any multi-metric query where at least one metric keyword matches the alias table.

---

### AREA E — TESTS (actual assertions read)

All test files are in `backend/tests/`. No test files exist in `tests/` (only a `questions/` subdirectory).

#### E.1 — `test_calculation_agent.py` (120 lines)

| Test | What it asserts | Issue |
|---|---|---|
| `TestSafeEvalExpression::test_basic_division` | `_safe_eval_expression("metric1 / metric2", {1.0, 0.5})` returns `0.5` | No issue |
| `TestSafeEvalExpression::test_rejects_import_injection` | Returns `None` for `__import__` expression | No issue — security test is correct |
| `TestHardcodedFormulasStructure::test_formula_evaluates_with_dummy_values` (line 60–66) | Evaluates every formula with `metric1=1.0, metric2=1.0, ...` and asserts `result is not None` | **ISSUE**: This test **passes for the duplicate `return on equity` entry** because the formula is identical to `roe`. It provides false confidence that the dead entry is valid and exercised. |
| `TestHardcodedFormulasStructure::test_formula_evaluates_with_dummy_values` (line 60–66) | Same test | **ISSUE**: Uses dummy values of `1.0` for all inputs. For `revenue growth`: `((metric2 - metric1) / metric1) * 100 = ((1.0 - 1.0) / 1.0) * 100 = 0.0` which is not `None`, so test passes. But this masks the real issue: with `metric1 == metric2`, growth is always `0`. **The test never catches zero-denominator cases** because all dummy values are `1.0` (non-zero). |
| `TestComputeAnswer::test_debt_to_equity_ratio` (line 71–86) | Mocks `fetch_metric` to return `[500.0, 1000.0]`; asserts `result["answer"] == 0.5` | **ISSUE**: This test asserts ROE/DtE with end-of-period equity (not average), encoding the wrong financial definition into the test suite. If ROE is later fixed to use average equity, this test breaks. |
| `TestComputeAnswer::test_returns_none_when_metric_missing` (line 105–119) | Mocks `fetch_metric` to return `[None, 1000.0]`; asserts result is `None` | No issue — correct behavior test |

**[SEVERITY: high]** — `backend/tests/test_calculation_agent.py:60–66`
- **What's wrong**: `test_formula_evaluates_with_dummy_values` passes for the dead `return on equity` formula entry and for the incorrect ROE definition. It tests only that formulas don't crash with all-1.0 inputs, not that they compute financially correct values.
- **Why it's wrong**: This test gives false confidence. Fixing the ROE formula or removing the duplicate entry will make the test pass for different reasons without any test being updated, and a developer has no signal that the financial logic was validated.
- **Expected behavior**: Tests should assert specific expected outputs with real-scale values (e.g., Net profit = 500, Networth_start = 2000, Networth_end = 2500 → ROE = 500/2250*100 = 22.22%).

#### E.2 — `test_clarifier_agent.py` (95 lines)

All 7 tests mock `app.core.clarifier_agent.client` and assert decomposition behavior. **No test asserts the clarifier's position in the pipeline** (before or after calculation agent). These tests are **not pipeline-order-aware** — they will not break if the clarifier is moved relative to the calculation agent.

**[SEVERITY: medium]** — `backend/tests/test_clarifier_agent.py` (entire file)
- **What's wrong**: The test file has no integration test verifying that `decompose_query` is called before `try_calculation` in `answer_query`. All tests are pure unit tests of the clarifier in isolation.
- **Why it's wrong**: Fixing the pipeline ordering bug (calc-before-clarifier) will not cause any test to fail. This means CI gives no protection against regression of the ordering fix once it's made.
- **Expected behavior**: Add an integration test that calls `answer_query` with a multi-metric question and asserts that `decompose_query` was invoked (via mock) before `try_calculation`.

#### E.3 — `test_router_agent.py` (125 lines)

| Test | What it asserts | Issue |
|---|---|---|
| `TestKeywordRoute::test_concall_trigger` (line 24–29) | `_keyword_route(...)` result has `"craftsman_automation_ltd_concall"` in `collections_searched` | **ISSUE**: Asserts `"craftsman_automation_ltd_concall"` (without `s`), but the RAG pipeline uses collection name `"craftsman_automation_ltd_concalls"` (with `s`) per `rag.py:508`. If the collection name is corrected to be consistent, this test breaks. |
| `TestKeywordRoute::test_pdf_annual_report_trigger` (line 31–36) | Asserts `"craftsman_automation_ltd_pdf"` in `collections_searched` | **ISSUE**: Same pattern — pipeline uses `"craftsman_automation_ltd_pdf_text"` not `"craftsman_automation_ltd_pdf"`. |
| All `TestRouteQuestionLLM` tests | Mock OpenAI response and assert routing fields | No issue with the mocking pattern itself |

**[SEVERITY: high]** — `backend/tests/test_router_agent.py:28` and `:35`
- **What's wrong**: Tests assert collection names `"craftsman_automation_ltd_concall"` (singular) and `"craftsman_automation_ltd_pdf"`, but the actual runtime collection names in `rag.py` are `"craftsman_automation_ltd_concalls"` (plural, line 508) and `"craftsman_automation_ltd_pdf_text"` (with `_text`, line 468). These tests are asserting names that **do not match the names used in production retrieval**.
- **Why it's wrong**: These tests pass because `_keyword_route` populates `collections_searched` with whatever name the keyword-routing logic generates, and the tests assert against that same name. But if the router generates the wrong collection name, the test still passes while retrieval silently queries a non-existent collection.
- **Expected behavior**: Tests should assert the exact collection names that exist in ChromaDB (i.e., with `s` and `_text`), or router logic should be corrected to output the canonical collection names.

#### E.4 — `test_chart_builder.py` (228 lines)

All 11 tests mock `fetch_metric`, `get_available_years`, and `plan_chart`. No formula registry touched. No scoring denominator asserted. These tests are independent of pipeline ordering. No issues related to the contamination or formula bugs.

---

### CONSOLIDATED FIX ORDER (Previous + Follow-up)

| Priority | Finding | Severity | File(s) |
|----------|---------|---------|---------|
| 1 | **ROE formula uses period-end equity, not average** (Area C) | High | `calculation_agent.py:59–66` |
| 2 | **Multi-metric queries partially answered by calc-agent** — confirmed, e.g. EBITDA+net margin query drops net margin (Area D.2) | High | `rag.py:346–402` |
| 3 | **`return on equity` is dead duplicate registry entry** (Area C) | High | `calculation_agent.py:68–76` |
| 4 | **agnostic_40.json has Astral-hardcoded routing & source, breaks Craftsman citation scoring for 40 questions** (Area A.2) | High | `agnostic_40.json` |
| 5 | **Test collection names don't match production names** (Area E.3) | High | `test_router_agent.py:28,35` |
| 6 | **astral100test.json / craftsman100test.json are malformed (multi-array JSON)** (Area A.1) | High | root-level `*test.json` |
| 7 | **Unit handling discards magnitude suffix** (original audit §2) | High | `calculation_agent.py:317` |
| 8 | **3 orphan questions (C4, C5, C8) in _100.json files not in component files** (Area A.4) | Medium | `astral_100.json`, `craftsman_100.json` |
| 9 | **Craftsman C4/C8/C5 question text has Astral business context** (Area B — orphan file only) | Medium | `craftsman_100.json` |
| 10 | **Revenue growth formula silently uses only years[0] and years[1] for 3+ year queries** (Area C) | Medium | `calculation_agent.py:42–48` |
| 11 | **EBITDA assumed to be a stored field; silently falls to RAG if not present** (Area C) | Medium | `calculation_agent.py:32–41` |
| 12 | **div-by-zero returns None silently — no log warning** (Area D.1 correction) | Medium | `calculation_agent.py:379` |
| 13 | **Shared ID namespace between astral_100 and craftsman_100** (Area A.2) | Medium | `astral_100.json`, `craftsman_100.json` |
| 14 | **Scoring denominator = len(results), not expected count** (original audit §4) | Medium | `score_benchmark.py:282` |
| 15 | **run_benchmark.py and score_benchmark.py load different file sets** (Area A.3) | Medium | `run_benchmark.py`, `score_benchmark.py` |
| 16 | **test_formula_evaluates_with_dummy_values encodes wrong ROE definition** (Area E.1) | High | `test_calculation_agent.py:60–66` |
| 17 | **No integration test for clarifier-before-calculation ordering** (Area E.2) | Medium | `test_clarifier_agent.py` |
| 18 | **Missing metadata company scoping in fallback queries** (original audit §3) | Medium | `rag.py:475` |
| 19 | **Stale scratch scripts polluting repo** (original audit §5) | Low | various |
