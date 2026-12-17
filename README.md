# AI Knowledge Assistant

A modular Python RAG application with a custom React + Tailwind workspace and a FastAPI interface. It supports PDF, DOCX, TXT, Markdown, CSV, and public website sources; persistent ChromaDB with HuggingFace embeddings; grounded Gemini answers with verified source citations; and SQLite-backed conversation history. The existing Streamlit interface remains available as a fallback.

## Requirements

- Python 3.11 or newer
- Node.js 20 or newer and npm
- A Gemini API key
- Internet access for package installation, model download, website ingestion, and Gemini requests

## Create and install the virtual environment (Windows PowerShell)

From the project directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

If `.env` already exists, keep it; do not overwrite it. Add `GEMINI_API_KEY` there if needed. The key stays on the Python backend and must never be placed in a `VITE_*` variable. Do not commit `.env` or paste a real key into Python source. If PowerShell blocks activation, use the Python executable directly instead:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

On macOS/Linux, create and activate the environment with:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

## Run the React application (recommended)

On Windows, double-click `START_AI_ASSISTANT.bat` to start the FastAPI backend and React development server in separate terminal windows. It checks the virtual environment, Node/npm, frontend dependencies, and ports; waits for both services; then opens `http://127.0.0.1:5173`. Double-click `STOP_AI_ASSISTANT.bat` to stop only process trees launched by that startup file. If either required port is already in use, startup reports the owner and does not start duplicate servers.

The batch files use the PowerShell helpers in `scripts/`; they do not install dependencies or alter `.env`, ChromaDB, documents, or conversation history.

Start the backend in one PowerShell terminal from the project root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

In a second terminal, start the Vite frontend:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. Vite proxies `/api` to the local FastAPI server. The API documentation is at `http://127.0.0.1:8000/docs`; `GET /api/health` is a lightweight process health check. `FRONTEND_ORIGINS` can optionally be set in the backend `.env` to a comma-separated list of explicit HTTP(S) origins when hosting the frontend separately. Do not use `*` or configure credentials for CORS.

To build the frontend and serve it from FastAPI instead:

```powershell
cd frontend
npm install
npm run build
cd ..
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Then open `http://127.0.0.1:8000`.

The backend stages browser uploads in a temporary directory using generated IDs, enforces the existing file-size/type checks, and removes staged file bytes after indexing or failure. It does not expose a path-based file API. The default CORS allowlist is limited to the two local Vite origins; keep the API bound to localhost for local use.

## Run the Streamlit fallback

Use this instead of FastAPI when you want the existing Streamlit UI:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The first indexing run downloads the configured HuggingFace embedding model. ChromaDB data and the SQLite conversation database are written under `data/` by default; both are excluded from Git. Set `CHROMA_DIRECTORY` and `SQLITE_PATH` to persistent mounted storage paths when deploying.

Run only one UI backend process at a time against the same local ChromaDB and SQLite files. Do not run the Streamlit fallback and FastAPI simultaneously while indexing or changing conversation data.

## Test

```powershell
.\.venv\Scripts\python.exe -m pytest
cd frontend
npm run build
```

## Document ingestion

`ingestion/document_loader.py` extracts PDF pages, DOCX paragraphs/tables, UTF-8 TXT/Markdown, and CSV rows. Each extracted record includes a stable content-based `document_id`, source name, and file type; PDF page numbers and CSV row numbers are retained as metadata. Uploads default to a 50 MB per-file limit, configured by `MAX_UPLOAD_MB`.

`ingestion/chunking.py` applies the configured `CHUNK_SIZE` and `CHUNK_OVERLAP` while preserving document metadata. `ingestion/pipeline.py` combines extraction, chunking, and Chroma indexing. It skips already-indexed chunks and replaces stale chunks if a source changes. Website documents use stable IDs derived from their source URL.

`ingestion/loaders.py` extracts website text, removes common navigation and promotional elements, checks `robots.txt`, validates redirect destinations, and rate-limits requests per host. Optional same-host crawling defaults to a maximum of 20 pages per submitted URL and is bounded by `MAX_CRAWL_PAGES`; `WEB_RATE_LIMIT_SECONDS` configures the delay. You are responsible for confirming website terms permit indexing. DNS checks are not a substitute for deployment-level outbound network restrictions.

`embeddings/provider.py` caches the configured HuggingFace model. `vectorstore/chroma_store.py` opens a persistent Chroma collection, indexes document and website chunks incrementally, and provides document/source deletion. Different embedding model names are routed to separate collections so their vector spaces are not mixed. Chroma reopens existing persisted collections from `CHROMA_DIRECTORY` at startup.

Use `retrieval.Retriever(vector_store, k=...)` for reusable similarity search. `k` defaults to `RETRIEVAL_K`; `search(query, metadata_filter=...)` can additionally constrain results by Chroma metadata.

## Question answering

Each chat turn performs a new Chroma similarity search before answer generation. `generation.pipeline.answer_question` joins retrieval with a provider-neutral answer interface; Gemini is the currently supported provider and remains the default (`ANSWER_PROVIDER=gemini`). Provider adapters implement token counting and generation while the shared layer owns context fitting and citation validation. This keeps future LLM integrations separate from retrieval, Tavily, and conversation storage. Simple questions use `RETRIEVAL_K`; conceptual, detailed, comparison, procedural, and summary questions use `RETRIEVAL_K_DETAILED` (default 8) so broader questions can draw on more passages. Comparison intent takes priority over brevity wording, so requests like “compare these briefly” remain a compact comparison instead of collapsing into a generic short answer. Retrieved passages are the highest-priority factual evidence; if they are missing or unrelated, Gemini answers using general knowledge instead of requiring an upload. Bounded conversation history helps resolve follow-ups. Retrieved passages and history are serialized as untrusted data, and conflicting claims are instructed to remain separately attributed.

The active provider returns a structured JSON object whose answer is Markdown. The prompt adapts answer depth to question intent, and the application validates each inline citation against IDs from the current retrieval before attaching source metadata and supporting passages. A redundant model-generated citation-ID list is deliberately not used; it could disagree with otherwise valid inline citations. Invalid markers are removed and warned about; uncited answers remain intact, and no document citations are fabricated for general-knowledge claims. The response identifies its origin as uploaded knowledge, web search, a mixture, general knowledge, or uncertain based on verified citations and the model's uncertainty flag. Input tokens are counted before generation; context is reduced to fit `GEMINI_INPUT_TOKEN_BUDGET`. Output is capped by `GEMINI_MAX_OUTPUT_TOKENS` (default 4096); a Gemini max-token finish is reported as an error rather than returning a silently truncated answer. Gemini requests time out after 90 seconds by default; `GEMINI_TIMEOUT_SECONDS` and history/context limits are configurable in `.env.example`.

### Optional Tavily web search

The chat composer’s **Search the Web** option uses Tavily only to retrieve live web excerpts; Gemini still generates the answer. Configure `TAVILY_API_KEY` in the backend `.env` and restart the API. The key is never sent to the React app. With the toggle off, chat uses ChromaDB when available and Gemini general knowledge when retrieved passages do not answer the question. With it on, Tavily results are combined with selected ChromaDB passages and use the same per-turn citation validation; document citations and web citations are presented separately. A Tavily failure or empty result produces a clear warning while Gemini continues with documents or general knowledge. `/api/status` exposes only whether Tavily is configured, never the key. `TAVILY_TIMEOUT_SECONDS` defaults to 15 seconds. The repository `.env` is not altered by this integration; configure keys locally when desired.

## React interface and API

The React/Vite application is under `frontend/`; reusable workspace components are in `frontend/src/components/`. It presents live backend statistics, source upload and URL indexing, per-source statuses, source selection, searchable conversations, Markdown chat, expandable verified citations, and a first-open animated introduction. The intro uses the muted video in `frontend/public/assets/ai-opening.mp4`, with the animated neural-network visual retained as a playback fallback; the video can be replaced at that path without changing application code. Conversation deletion briefly plays the muted video in `frontend/public/assets/ai-delete.mp4` while the existing delete request completes. RAG answer generation uses `frontend/public/assets/ai-thinking.mp4` as a muted thinking animation in the main and floating chat interfaces, with a reduced-motion and video-load fallback. File uploads and source indexing use `frontend/public/assets/ai-processing.mp4` in the Library while existing upload or indexing requests are active. Projects organize links to existing indexed sources without copying or changing ChromaDB records; chats started in a project retrieve only from sources attached to it.

FastAPI routes in `api/` call the existing ingestion functions, Chroma store, retrieval-and-generation pipeline, and SQLite conversation store. In particular, chat requests use `generation.pipeline.answer_question`; no RAG pipeline is duplicated. Project links and conversation rename/archive preferences are stored separately in `workspace.sqlite3` beside the configured conversation database, leaving existing conversation messages and ChromaDB data untouched. Gemini state is reported as connected only after a successful generation request in the current API process. Health checks do not call Gemini, and API responses never contain the Gemini key.

Image Studio reports whether a real image-generation backend is configured. No image-generation provider is currently included or configured, so generation and downloads remain disabled until a provider integration and backend-only credentials are deliberately added. The existing Gemini text model is not treated as an image generator, and the UI never displays simulated images.

The existing Streamlit components remain under `components/` and are not used by the React runtime.

## Configuration

Settings can be provided in `.env`; see `.env.example`. The Gemini key is read from the environment and is never embedded in source. In hosted deployments, use the platform's secret manager instead of committing or distributing `.env`.

## Layout

- `config/` — validated environment-backed settings
- `api/` — FastAPI routes, request schemas, and browser upload staging
- `frontend/` — React, Vite, Tailwind CSS, and API client
- `ingestion/` — file and website extraction plus chunking
- `embeddings/` — HuggingFace embedding model
- `vectorstore/` — persistent ChromaDB operations
- `retrieval/` — similarity search
- `generation/` — Gemini answer generation and citations
- `utils/` — citations and SQLite conversation history
- `tests/` — focused ingestion and citation tests

## Deployment notes

The website loader accepts HTTP(S), checks DNS results against non-public IP ranges, and revalidates redirect targets. For production, also enforce outbound network restrictions at the hosting layer to mitigate DNS rebinding and restrict access to internal services. Add authentication, rate limiting, durable shared storage, and monitoring before exposing the app to multiple users. Local ChromaDB and SQLite are suitable for development or a single-instance deployment, not concurrent multi-instance scaling.
