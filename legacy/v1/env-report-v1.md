# FinBot v1 Python Environment Report

Generated from `venv\Scripts\python.exe` (read-only inspection). Full `pip freeze` snapshot saved to [`requirements-freeze-v1.txt`](requirements-freeze-v1.txt).

## 1. Python & PyTorch Runtime

- **Python version:** `Python 3.10.0`
- **PyTorch (`torch.__version__`):** `2.7.1+cu118` (CUDA build)
- **CUDA version (`torch.version.cuda`):** `11.8`
- **`torch.cuda.is_available()`:** `True`

## 2. Declared Requirements vs. Installed `venv`

| Source | Declared Spec | Installed in `venv` | Match? |
| :--- | :--- | :--- | :--- |
| `backend/requirements.txt` | `chromadb==1.5.9` | `1.5.9` | Yes |
| `backend/requirements.txt` | `fastapi==0.128.0` | `0.136.3` | No |
| `backend/requirements.txt` | `PyMuPDF==1.27.2.3` | `1.27.2.3` | Yes |
| `backend/requirements.txt` | `langchain_text_splitters==1.1.2` | `1.1.2` | Yes |
| `backend/requirements.txt` | `loguru==0.7.3` | `0.7.3` | Yes |
| `backend/requirements.txt` | `matplotlib==3.8.3` | `3.10.9` | No |
| `backend/requirements.txt` | `openai==2.14.0` | `2.41.0` | No |
| `backend/requirements.txt` | `pandas==2.2.2` | `2.3.3` | No |
| `backend/requirements.txt` | `pdfplumber==0.11.9` | `0.11.9` | Yes |
| `backend/requirements.txt` | `pydantic==2.12.5` | `2.13.4` | No |
| `backend/requirements.txt` | `python-dotenv==1.2.1` | `1.2.2` | No |
| `backend/requirements.txt` | `python-multipart==0.0.22` | `0.0.32` | No |
| `backend/requirements.txt` | `prometheus-fastapi-instrumentator==7.0.0` | `7.0.0` | Yes |
| `backend/requirements.txt` | `reportlab==4.5.1` | `4.5.1` | Yes |
| `backend/requirements.txt` | `requests==2.31.0` | `2.34.2` | No |
| `backend/requirements.txt` | `sentence-transformers==5.5.1` | `5.5.1` | Yes |
| `backend/requirements.txt` | `uvicorn[standard]==0.40.0` | `0.49.0` | No |
| `backend/requirements-dev.txt` | `pytest>=8.0.0,<9.0.0` | *Not installed* | No |

## 3. Undeclared Dependencies Used by `backend/`

AST import scan of `backend/main.py`, `backend/config.py`, `backend/pdf_export.py`, `backend/app/`, and `backend/tests/` (note: `backend/app/core/build_prompt_restored.py` could not be parsed because it contains null bytes):

| Package | Installed Version | How `backend/` Uses It |
| :--- | :--- | :--- |
| `openpyxl` | `3.1.5` | Runtime Excel engine required by `pd.read_excel(...)` in `backend/app/core/excel_processor.py` and `backend/app/core/ingestor.py` |
| `prometheus-client` | `0.25.0` | Directly imported as `prometheus_client` in `backend/app/core/metrics.py` and `backend/app/db/vector_store.py` (currently only present transitively via `prometheus-fastapi-instrumentator`) |

*(Note: `pytest` is imported in `backend/tests/` and declared in `backend/requirements-dev.txt`, but is not installed in `venv`.)*

## 4. Installed Packages Outside `backend/` Requirements (Likely Unused by Backend)

The following packages installed in `venv` are not in `backend/requirements.txt`, `backend/requirements-dev.txt`, or their transitive dependency closure (excluding `openpyxl`/`et_xmlfile`, which are used at runtime):

- **Legacy v1 eval / LangChain / LangGraph stack:** `ragas==0.3.1`, `datasets==5.0.0`, `pyarrow==24.0.0`, `tiktoken==0.13.0`, `langchain==1.3.2`, `langchain-community==0.3.31`, `langchain-openai==1.2.2`, `langgraph==1.2.2`, `langgraph-checkpoint==4.1.1`, `langgraph-prebuilt==1.1.0`, `langgraph-sdk==0.3.15`, `SQLAlchemy==2.0.50`, `greenlet==3.5.1`, `dataclasses-json==0.6.7`, `marshmallow==3.26.2`, `typing-inspect==0.9.0`, `httpx-sse==0.4.3`, `ormsgpack==1.12.2`, `diskcache==5.6.3`, `dill==0.4.1`, `multiprocess==0.70.19`, `appdirs==1.4.4`
- **HTML-to-PDF stack (unused; `pdf_export.py` uses `reportlab`):** `weasyprint==69.0`, `pydyf==0.12.1`, `pyphen==0.17.2`, `cssselect2==0.9.0`, `tinycss2==1.5.1`, `tinyhtml5==2.1.0`, `brotli==1.2.0`, `zopfli==0.4.3`
- **IPython / Jupyter / nbconvert stack:** `ipython==8.12.3`, `jupyter_client==8.9.0`, `jupyter_core==5.9.1`, `jupyterlab_pygments==0.3.0`, `nbclient==0.11.0`, `nbconvert==7.17.1`, `nbformat==5.10.4`, `mistune==3.2.1`, `bleach==6.4.0`, `beautifulsoup4==4.14.3`, `soupsieve==2.8.4`, `defusedxml==0.7.1`, `fastjsonschema==2.21.2`, `pandocfilters==1.5.1`, `traitlets==5.15.1`, `tornado==6.5.6`, `pyzmq==27.1.0`, `jedi==0.20.0`, `parso==0.8.7`, `prompt_toolkit==3.0.52`, `stack-data==0.6.3`, `executing==2.2.1`, `asttokens==3.0.1`, `pure_eval==0.2.3`, `backcall==0.2.0`, `decorator==5.3.1`, `pickleshare==0.7.5`, `matplotlib-inline==0.2.2`, `webencodings==0.5.1`, `wcwidth==0.8.0`, `nest-asyncio==1.6.0`, `platformdirs==4.10.0`
- **Packaging / CLI tools:** `pipreqs==0.5.0`, `docopt==0.6.2`, `yarg==0.1.9`, `pip==21.2.3`
