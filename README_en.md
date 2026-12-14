<div dir="ltr">

<p align="center">
  <strong><a href="README.md">العربية (الرئيسية)</a></strong> | <strong>English</strong>
</p>

<h1 align="center">Document AI Assistant — Bilingual RAG System</h1>

<p align="center">
  A full-featured web application powered by <strong>Retrieval-Augmented Generation (RAG)</strong> that enables users to upload Arabic and English documents, index them locally in a persistent vector database, and interact with them through a modern chat interface to obtain accurate, source-cited answers with page numbers.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/uv-Package_Manager-DE5FE9?style=for-the-badge&logo=uv&logoColor=white" alt="uv" />
  <img src="https://img.shields.io/badge/FastAPI-0.168-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/LangChain-1.6-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white" alt="LangChain" />
  <img src="https://img.shields.io/badge/ChromaDB-Vector_Store-FF6B35?style=for-the-badge&logo=databricks&logoColor=white" alt="ChromaDB" />
  <img src="https://img.shields.io/badge/Google_Gemini-API-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Google Gemini" />
  <img src="https://img.shields.io/badge/Pydantic-v2-E92063?style=for-the-badge&logo=pydantic&logoColor=white" alt="Pydantic" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white" alt="Tailwind CSS" />
  <img src="https://img.shields.io/badge/JavaScript-ES2023-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black" alt="JavaScript" />
  <img src="https://img.shields.io/badge/Pytest-9-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white" alt="Pytest" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="MIT License" />
</p>

---

## Table of Contents

- [Overview & Key Features](#overview--key-features)
- [Technology Stack](#technology-stack)
- [System Architecture & Data Flow](#system-architecture--data-flow)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation & Setup from Scratch](#installation--setup-from-scratch)
- [Supported Formats & Usage](#supported-formats--usage)
- [RAG Components & Advanced Features](#rag-components--advanced-features)
- [Security & Data Protection](#security--data-protection)
- [Testing & Verification](#testing--verification)
- [Known Limitations](#known-limitations)
- [Future Roadmap](#future-roadmap)
- [Contributing](#contributing)
- [License](#license)

---

## Overview & Key Features

**Document AI Assistant** transforms static files and documents into a local, natural-language searchable knowledge base without running heavy local LLMs on the user's machine. Text extraction, cleaning, chunking, vector persistence (`ChromaDB`), and the web server/UI all run locally, while embeddings and answer generation are handled through **Google Gemini Cloud APIs**.

### Key Features

- **Full Bilingual Support (Arabic & English):**
  - Arabic is the default language with complete **RTL** layout support alongside **LTR** English mode.
  - Centralized i18n dictionary (`localization/ar.json` and `localization/en.json`) with zero scattered UI strings.
  - Supports questions in Arabic or English (including mixed Arabic queries containing English technical terms) and always responds in the question's language, while automatically aligning embedded English blocks LTR inside Arabic UI.
- **Modern Responsive Web UI with Light & Dark Modes:**
  - Fast, zero-CDN-blocking web interface built with **HTML5 + Tailwind CSS 4 + JavaScript**.
  - Instant switching between **Light Mode** and **Dark Mode** with local persistence for both language and theme preferences.
- **Intelligent Multi-Format Document Processing:**
  - Supports `.pdf`, `.docx`, `.txt`, `.md`, and `.html`, extracting PDF page numbers and preserving headings, paragraphs, and tables in reading order for Word files.
  - Detects scanned/image-only PDFs (without a text layer) and informs the user that **OCR** is required instead of falsely claiming indexing success.
  - Prevents duplicate indexing via `SHA-256` content hashing while supporting 1-click reprocessing with customizable `Chunk Size` and `Chunk Overlap`.
- **Grounded, Source-Cited Generation:**
  - Strict prompt rules enforce reliance on retrieved context only, prevent fabrication, and explicitly state when information is insufficient.
  - Displays cited sources with filename, page number (when available), relevance score, and text snippet.
  - Decouples chat history from the vector store so clicking **New Chat** clears only session messages while keeping indexed documents intact.
- **Advanced & Extensible RAG Capabilities:**
  - **Semantic Search**, **BM25 Keyword Search**, and **Hybrid Search (Reciprocal Rank Fusion - RRF)**.
  - Lightweight **Relevance Reranking** to boost top-chunk precision.
  - Built-in evaluation module computing **Context Precision**, **Context Recall**, and **Faithfulness**.

---

## Technology Stack

| Layer | Technologies & Libraries | Primary Responsibility |
| --- | --- | --- |
| **Runtime & Packaging** | Python 3.12+, `uv` (`pyproject.toml` + `uv.lock`) | Cross-platform isolated environment & dependency management |
| **Web Server & API** | FastAPI, Uvicorn, Pydantic v2, `python-multipart` | Serving web frontend, REST endpoints, and request validation |
| **RAG Orchestration** | LangChain, `langchain-core`, `langchain-text-splitters` | Chain composition, text splitting, and retriever integration |
| **Cloud Models** | `google-genai`, `langchain-google-genai` | Embeddings (`gemini-embedding-001`) & generation (`gemini-3.5-flash-lite`) |
| **Vector Store** | ChromaDB, `langchain-chroma` | Local persistent vector storage and semantic similarity search |
| **Document Loaders** | PyMuPDF, `python-docx`, BeautifulSoup4, `lxml` | Text extraction for PDF, Word, HTML, and Arabic encodings |
| **Hybrid Search & Resilience** | `rank-bm25`, `tenacity` | Bilingual keyword scoring and rate-limit retry with backoff |
| **Web Frontend** | HTML5, Tailwind CSS 4, JavaScript | Interactive responsive UI with RTL/LTR and Light/Dark Mode |
| **Config & Testing** | `pydantic-settings`, `python-dotenv`, Pytest | Secret configuration management and full-stack test suite |

---

## System Architecture & Data Flow

The system operates through two decoupled pipelines coordinated by `RAGPipeline` in `core/pipeline.py`:

1. **Ingestion Pipeline:** Validates file extension, size, binary signature, and `SHA-256` hash to prevent duplicate work; extracts text and metadata (or flags scanned PDFs needing OCR); cleans and splits text into overlapping chunks; generates vectors via **Google Gemini Embeddings API**; and persists them in **ChromaDB**.
2. **Query & Evaluation Pipeline:** Detects the question language (Arabic/English), retrieves top matching chunks using Semantic, BM25, or Hybrid (RRF) search with optional reranking, generates a concise grounded answer via **Google Gemini API** with source citations and page numbers, and optionally computes evaluation metrics.

<div align="center">

```mermaid
flowchart TB
    subgraph Ingestion["Document Ingestion & Indexing Pipeline"]
        direction LR
        U1["User<br/>(Upload PDF / DOCX / TXT / MD / HTML)"] --> VAL["File Validation<br/>Extension + Size + Signature + SHA-256"]
        VAL -->|"Duplicate with same settings"| SKIP["Skip Re-indexing<br/>Return Existing Record"]
        VAL -->|"New file or force reprocess"| LOAD["Document Loaders<br/>(PyMuPDF / python-docx / BS4)"]
        LOAD -->|"Image-only PDF"| OCR["Record Status: Needs OCR<br/>Alert User Explicitly"]
        LOAD -->|"Extracted text + page numbers"| CLEAN["Text Cleaning & Chunking<br/>(NFKC + Chunk Size & Overlap + Metadata)"]
        CLEAN --> EMB["Google Gemini Embeddings API<br/>(gemini-embedding-001 · 3072 dim)"]
        EMB --> DB[("ChromaDB Persistent Storage<br/>data/chroma_db/ + registry.json")]
    end

    subgraph Query["RAG Retrieval, Generation & Evaluation Pipeline"]
        direction LR
        Q1["User Question<br/>(Arabic / English / Mixed)"] --> LANG["Language Detection<br/>(Arabic / English)"]
        LANG --> RET["Retrieval Layer<br/>(Semantic / BM25 / Hybrid RRF)"]
        DB --> RET
        RET -->|"Reranking enabled"| RERANK["Relevance Reranker<br/>(Score + Query Term Coverage)"]
        RET -->|"Reranking disabled"| GEN
        RERANK --> GEN["Google Gemini API<br/>(Grounded Prompt + Concise Synthesis)"]
        GEN -->|"Sufficient context"| ANS["Answer in Question Language<br/>+ File & Page Citations"]
        GEN -->|"Insufficient context"| REF["Explicit Insufficient-Context Notice"]
        ANS --> UI["Web UI & Evaluation Module<br/>(Precision / Recall / Faithfulness)"]
    end
```

</div>

---

## Project Structure

```text
Document_AI_Assistant/
├── LICENSE                       # MIT License (Yahya-Studio)
├── README.md                     # Primary Arabic documentation
├── README_en.md                  # Matching English documentation
├── pyproject.toml                # UV project metadata and dependencies
├── uv.lock                       # Reproducible dependency lockfile
├── .env.example                  # Environment variable template (no real keys)
├── .gitignore                    # Excludes .env, .venv, and local data/
├── app.py                        # FastAPI server, REST endpoints, and static serving
│
├── frontend/                     # Modern Web Interface
│   ├── index.html                # Semantic HTML5 shell with RTL/LTR & accessibility
│   ├── tailwind.css              # Pre-built local Tailwind CSS 4 bundle (zero CDN lag)
│   ├── styles.css                # Theme tokens, scrollbars, and bidirectional prose styling
│   └── app.js                    # Client controller for chat, uploads, eval, and i18n
│
├── config/
│   └── settings.py               # Centralized Pydantic configuration & validation
├── core/
│   ├── models.py                 # Domain models (DocumentRecord, RAGResponse, Citations)
│   ├── exceptions.py             # Typed exception hierarchy with error codes
│   └── pipeline.py               # Main orchestrator (RAGPipeline)
├── loaders/                      # PDF, DOCX, TXT, MD, HTML loaders + factory
├── processing/                   # Text cleaner (cleaner.py) and chunker (chunker.py)
├── embeddings/                   # Gemini Embeddings wrapper with batching & retries
├── vectorstore/                  # Persistent ChromaDB wrapper & JSON document registry
├── retrieval/                    # Semantic, BM25 keyword, Hybrid (RRF), and Reranker
├── generation/                   # Grounded prompt templates & Gemini answer generator
├── evaluation/                   # Context Precision, Context Recall, and Faithfulness
├── localization/                 # Centralized translations (ar.json, en.json, i18n.py)
├── utils/                        # Hashing, validators, language detection, preferences, logger
├── data/                         # Local persistent storage (ChromaDB, registry, preferences)
└── tests/                        # Comprehensive Pytest suite for all layers & API
```

---

## Prerequisites

The project runs cross-platform across **Windows**, **macOS**, and **Linux**:

- **Python 3.12+** (tested on Python 3.13)
- **[uv](https://docs.astral.sh/uv/)** for isolated virtual environment and dependency management
- A valid **Google Gemini API Key** from [Google AI Studio](https://aistudio.google.com/)
- Internet connectivity for **Google Gemini API** calls

---

## Installation & Setup from Scratch

### 1. Install `uv` (if not already installed)

**On Linux & macOS:**

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**On Windows (PowerShell):**

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Clone the Repository & Install Dependencies

```bash
git clone https://github.com/Yahya-Studio/Document_AI_Assistant.git
cd Document_AI_Assistant
uv sync
```

> `uv sync` creates an isolated `.venv` inside the project directory and installs a compatible Python runtime along with all exact versions pinned in `uv.lock`, without affecting system-wide packages.

### 3. Obtain a Gemini API Key & Configure `.env`

1. Visit [Google AI Studio](https://aistudio.google.com/) and generate a new API key.
2. Copy `.env.example` to `.env`:

**On Linux & macOS:**

```bash
cp .env.example .env
```

**On Windows (PowerShell / CMD):**

```powershell
copy .env.example .env
```

3. Open `.env` and set your actual `GEMINI_API_KEY`:

```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_CHAT_MODEL=gemini-3.5-flash-lite
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
GEMINI_TEMPERATURE=0.2

CHROMA_PERSIST_DIR=data/chroma_db
CHROMA_COLLECTION_NAME=documents

CHUNK_SIZE=1000
CHUNK_OVERLAP=200
MAX_FILE_SIZE_MB=25

RETRIEVAL_TOP_K=4
SEARCH_MODE=semantic
ENABLE_RERANKING=false

DEFAULT_LANGUAGE=ar
DEFAULT_THEME=light
```

### 4. Run the Application

```bash
uv run python app.py
```

Or run Uvicorn directly with auto-reload during development:

```bash
uv run uvicorn app:app --host 127.0.0.1 --port 8000 --reload
```

Once running, open your browser at:

```text
http://127.0.0.1:8000
```

---

## Supported Formats & Usage

### Supported File Formats

1. **PDF (`.pdf`)**: Per-page text extraction preserving page numbers and logical Arabic reading order, plus automatic detection of scanned image-only PDFs requiring OCR.
2. **Microsoft Word (`.docx`)**: Extracts headings, paragraphs, and tables in their exact document order.
3. **Plain Text (`.txt`)**: Supports `UTF-8`, `UTF-16`, and Arabic encodings (`cp1256`, `iso-8859-6`).
4. **Markdown (`.md`)**: Clean extraction of structured Markdown content.
5. **HTML (`.html`)**: Extracts readable text and formatted tables while stripping `<script>` and `<style>` blocks.

### Usage Workflow

1. Open the **Documents** tab, drag and drop one or more files, and click **Upload & Process**.
2. Monitor each file's status (`Ready` / `Needs OCR` / `Failed`), **Reprocess** files after adjusting chunk settings, or **Delete** any document to permanently remove its vectors from ChromaDB.
3. Switch to the **Chat** tab and ask questions in Arabic or English (optionally filtering by a specific document).
4. Expand the **Sources** section below any answer to inspect filenames, page numbers, relevance scores, and snippets.
5. Use **New Chat** in the sidebar to clear conversation messages without touching indexed documents.

---

## RAG Components & Advanced Features

- **Embeddings (`embeddings/gemini_embeddings.py`):** Uses `gemini-embedding-001` with `RETRIEVAL_DOCUMENT` for indexing and `RETRIEVAL_QUERY` for search, batched requests, and exponential backoff (`tenacity`) on rate limits.
- **Vector Store (`vectorstore/chroma_store.py`):** Local persistent storage in `data/chroma_db/` using cosine distance, preserving indexed knowledge across application restarts.
- **Retrieval (`retrieval/`):**
  - **Semantic Search:** Vector similarity search in ChromaDB.
  - **Keyword Search (`BM25`):** Lightweight bilingual keyword ranking with search-time Arabic normalization.
  - **Hybrid Search (`RRF`):** Combines semantic and BM25 rankings using Reciprocal Rank Fusion.
  - **Reranking:** Re-scores candidate chunks by blending retrieval score with query-term coverage and phrase matching.
- **Generation (`generation/gemini_generator.py`):** Produces concise, synthesized answers via Google Gemini API strictly grounded in retrieved chunks.
- **Quality Evaluation (`evaluation/metrics.py`):**
  - **Context Precision:** Measures relevance and ranking quality of retrieved chunks.
  - **Faithfulness:** Measures how well the generated answer is grounded in retrieved context.
  - **Context Recall:** Measures reference-fact coverage (requires a user-supplied **Ground Truth** answer, which is clearly noted when omitted).

---

## Security & Data Protection

- API keys live strictly inside `.env` and are excluded from version control via `.gitignore`.
- Automatic secret redaction (`SecretRedactionFilter` and `redact_secrets`) strips API keys and tokens from logs and error responses.
- Strict validation of file extensions, maximum upload size, and binary signatures (`%PDF-`, `PK`, rejecting disguised binary files).
- Safe DOM rendering in the frontend via `textContent` (no raw `innerHTML`) to prevent **XSS** attacks.

---

## Testing & Verification

Run the full unit, integration, and web API test suite via `uv`:

```bash
uv run pytest
```

The test suite (`30` tests) covers configuration & security, all 5 document loaders & OCR detection, text cleaning & chunking, ChromaDB persistence & deletion, deduplication & reprocessing, BM25/Hybrid/Reranking, evaluation metrics, centralized localization, and FastAPI/frontend serving.

---

## Known Limitations

- **Scanned PDFs:** Image-only PDFs are automatically detected and flagged as needing OCR rather than running heavy local OCR engines on the user's device.
- **Context Recall Metric:** Requires a ground-truth reference answer provided by the user or an evaluation dataset.
- **Cloud Latency:** Embedding and generation response times depend on internet connectivity and Google Gemini API rate limits.

---

## Future Roadmap

- Optional cloud vision OCR extraction for scanned image-based PDFs.
- Persistent multi-session chat history stored locally in SQLite.
- Batch evaluation over predefined Q&A datasets with `JSON` / `CSV` report export.
- Multi-document selection filter directly inside the chat composer.

---

## Contributing

Contributions are welcome:

1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/amazing-feature`).
3. Make your changes and verify all tests pass (`uv run pytest`).
4. Commit your changes (`git commit -m "Add amazing feature"`).
5. Push the branch (`git push origin feature/amazing-feature`) and open a Pull Request.

---

## License

This project is licensed under the **MIT License** — Copyright © 2026 **[Yahya-Studio](https://github.com/Yahya-Studio)**. See [LICENSE](LICENSE) for details.

</div>
