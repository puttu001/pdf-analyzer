# PDF Analyzer

This project is a FastAPI-based service to upload PDFs, extract text, and query the content using a chat-style UI. The current codebase contains an implemented proof-of-concept with non-blocking upload handling, safe PDF extraction, a conversation context manager, and a front-end chat screen for asking questions about an uploaded PDF.


- Non-blocking file uploads: uploaded files are streamed to disk using `aiofiles` to avoid blocking the event loop.
- PDF extraction: `src/services/pdf_reader.py` uses PyMuPDF (`fitz`) to extract text and a chunking helper to split text into manageable chunks.
- Context manager: `src/services/context_manager.py` saves per-user conversation context as JSON files in `src/data/context/`.
- Chat UI: `frontend/templates/query.html` is a chat-style interface that posts queries to the backend and displays agent responses in bubbles.
- Routes: `src/routes/routers.py` contains endpoints for uploading, querying, and summarization (which call into the services layer). Uploads save a `.pdf` and a `.txt` version of extracted text.
- OpenAI client integration: the project supports calling OpenAI APIs (client created from an API key read from `.env`) — see configuration notes below.

Project structure (important files)

```
src/
	├─ main.py                # FastAPI app entry
	├─ routes/routers.py      # Upload, query, and summarize endpoints
	├─ services/
	|   ├─ pdf_reader.py      # PDF extraction + chunking
	|   ├─ vector_store.py    # placeholder vector store
	|   └─ context_manager.py # per-user JSON context
	├─ utils/
	|   ├─ config.py          # loads .env and paths
	|   └─ helpers.py         # file save helpers (uses aiofiles)
	└─ data/uploads/          # uploaded pdfs + extracted .txt files

frontend/
	└─ templates/
		 ├─ index.html          # upload page (simple form)
		 └─ query.html          # chat-style UI

.env                       # local environment (OPENAI_API_KEY)
requirements.txt           # Python dependencies
```

# Pre-Requisites
- An GEMINI API Key

Getting started (local)

1. Create and activate a virtualenv (Windows PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
# Recommended Python: 3.10 or 3.11
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Provide your Google API key in a `.env` at the project root (optional if you don't use OpenAI features):

```
GOOGLE_API_KEY=sk-xxxx...
```

4. Run the app:

```powershell
uvicorn src.main:app --reload
```

# PDF Analyzer (pdf-analyzer)

A small PDF ingestion + retrieval (RAG) service that extracts text from uploaded PDFs, splits them into chunks, computes vector embeddings, stores them in a ChromaDB vector store, and answers queries using an LLM (Google Gemini in this project).

This README documents the project, architecture, how to run it locally on Windows PowerShell, API endpoints, and troubleshooting notes (including a documented fix for the common embedding-dimension mismatch error).

---

## Project overview

- Purpose: Allow users to upload PDF files, extract and index the text as vectors, and serve question-answering or summarization requests over that content.
- Key features:
	- PDF text extraction
	- Chunking for RAG
	- Vector embedding & persistent ChromaDB store
	- Query endpoints: direct query, RAG-based query, summarization
	- Uses Google Generative AI (Gemini) for generation and optionally for embeddings

---

## Tech stack

- Python 3.10+ (project uses modern typing and async I/O)
- FastAPI (HTTP API)
- ChromaDB (persistent local vector store)
- sentence-transformers (`all-mpnet-base-v2`) for local embeddings (768-dim)
- Google Generative AI SDK (`google.generativeai`) for LLM generation (Gemini) and optional embeddings (`models/text-embedding-004`, 384-dim)
- aiofiles for async file operations
- docker (optional) — project includes a Dockerfile

---

## Repository structure (key files)

- `src/`
	- `routes/api.py` — FastAPI endpoints (upload, embed, query, summarize, RAG query)
	- `services/vector_store.py` — Chroma client + local SentenceTransformer embedder + get_embedding
	- `services/pdf_reader.py` — PDF text extraction and chunking (used by upload and embed endpoints)
	- `utils/helpers.py` — helper functions, including `gemini_embed` (Gemini embedding helper)
	- `utils/config.py` — settings (paths, API keys) used across the app
	- `data/uploads/` — where uploaded text files are stored
	- `data/vectors/` — Chroma persistent DB files
- `try.py` — small script used to create/delete collections or experiment locally
- `requirements.txt` — dependency list

---

## High-level architecture / data flow

1. User uploads a PDF via the `/upload` endpoint.
2. Server extracts text from the PDF and writes a `.txt` file to `src/data/uploads/`.
3. Server chunks the text into manageable pieces (configurable chunk size & overlap).
4. Embeddings for chunks are computed and stored in ChromaDB using `collection.add(...)`.
5. For search queries, a query embedding is computed and used to query the Chroma collection to retrieve top-k chunk candidates.
6. The retrieved context chunks are passed to the LLM to generate the final answer.

Note: Embedding model must match between indexing and querying. See Troubleshooting below for details on a common dimension mismatch issue.

---

## API endpoints (implemented in `src/routes/api.py`)

- GET `/` — health/status
- POST `/upload` — Uploads a PDF file, extracts text and writes a `.txt` in uploads. Returns number of chunks, file paths.
	- Request: multipart/form-data with `file` field
	- Response: JSON with file path, text path, char count, num_chunks

- POST `/embed_pdf` — Read the `.txt` of a given `file_name`, chunk it, compute embeddings and store them in Chroma.
	- Request body: JSON matching `EmbeddingRequest` (check `src/schema.py`) — usually contains `file_name`
	- Response: JSON message acknowledging number of indexed chunks

- POST `/query` — Direct LLM query over the full extracted text (no vector retrieval, passes the whole context to the model). Useful for small docs.
	- Request body: `QueryRequest` with `file_name` and `question`

- POST `/query_rag` — RAG-based querying: Chroma retrieves top-k chunks for `question`, then the LLM generates the final answer using those chunks as context.
	- Request body: `QueryRequest`
	- Response: JSON with answer and metadata

- POST `/summarize` — Returns a summary of the PDF content using the LLM.
	- Request body: `SummarizeRequest` (see `src/schema.py`)

---

## Running locally (Windows PowerShell)

1. Create and activate a Python virtual environment (recommended):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Set environment variables (PowerShell example):

```powershell
$env:GOOGLE_API_KEY = "your_google_api_key_here"
# Any other settings if required in src/utils/config.py
```

4. Start the FastAPI app (example; adapt to your project runner if different):

```powershell
# from the repo root
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

5. Open the interactive docs at `http://localhost:8000/docs` to test endpoints.

Docker: A `Dockerfile` is included for containerized runs. Build and run with Docker if preferred.

---

## Environment & configuration

Look in `src/utils/config.py` for configurable settings. Important ones usually include:

- `GOOGLE_API_KEY` — Gemini API key for the Generative AI SDK
- `VECTORS_DIR` — path used by ChromaDB persistent client (e.g., `src/data/vectors`)
- `UPLOADS_DIR` — where uploaded `.txt` files are written

Make sure these are set and directories are writable.

---

## Embedding-dimension mismatch (common error & diagnosis)

Symptom (error you may see):

```
RAG Query Failed: Collection expecting embedding with dimension of 768, got 384
```

Root cause (why this happens):

- The repository contains two different embedding code paths:
	- `src/services/vector_store.py` uses a local SentenceTransformer (`sentence-transformers/all-mpnet-base-v2`) which produces 768-dimensional embeddings. This is used for indexing (collection.add(..., embeddings=[...])).
	- `src/utils/helpers.py` includes `gemini_embed()` which calls `genai.embed_content(model="models/text-embedding-004")` — Gemini's `text-embedding-004` produces 384-dimensional embeddings.
- When you index with the mpnet encoder (768-dim) and later perform a Chroma `collection.query(query_texts=[...])`, Chroma will attempt to compute the query embedding itself (using whatever embedding function it has). If Chroma (or your environment) is wired to use a 384-dim embedder (Gemini or a different model), it will generate a 384-dim query embedding — creating a mismatch with stored 768-dim vectors.

Fixes (choose one):

1. Minimal / recommended (no re-indexing required): compute the query embedding using the same encoder you used to index and pass it to Chroma using `query_embeddings`:

	 - In `src/routes/api.py` `query_rag` handler, replace the use of `query_texts=[req.question]` with:

		 ```python
		 q_emb = get_embedding(req.question)
		 results = collection.query(query_embeddings=[q_emb], n_results=4)
		 ```

	 - This ensures the query embedding is 768-dim and matches the stored vectors.

2. Register the mpnet encoder as the collection's `embedding_function` (so `query_texts` will call the same encoder):

	 - When creating/getting the collection in `src/services/vector_store.py`, pass an `embedding_function` that wraps `embedder.encode(...)`.
	 - Example pattern (adapt to your chromadb version):

		 ```python
		 def _embed_texts(texts: list[str]) -> list[list[float]]:
				 return [embedder.encode(t).tolist() for t in texts]

		 collection = chroma_client.get_or_create_collection(
				 name="pdf_chunks_mpnet_v2",
				 embedding_function=_embed_texts
		 )
		 ```

	 - After this, `collection.query(query_texts=[...])` will call your mpnet encoder.

3. Re-index with the Gemini (384-dim) embedding model if you want to standardize on Gemini for both indexing & querying
	 - Delete the old mpnet collection and create a new collection, then index documents with `gemini_embed(...)` so stored vectors match the Gemini embedding size.

4. Avoid mixing embeddings — centralize embedding logic into a single `get_embedding()` function and use it for both indexing and querying.

Verification steps:

- Quick sanity checks in a Python REPL:

```python
from src.services.vector_store import get_embedding
v = get_embedding('test')
len(v)  # should be 768 for mpnet

from src.utils.helpers import gemini_embed
len(gemini_embed(['test'])[0])  # likely 384 for text-embedding-004
```

- After applying fix #1 or #2, exercise `/query_rag` with a known document and confirm you get results instead of the dimension error.

---






