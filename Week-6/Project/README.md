# AegisTech IT & SecOps Knowledge Assistant

A role-aware Retrieval-Augmented Generation (RAG) application for IT support and security operations knowledge.

The project combines a FastAPI backend with a Streamlit frontend. It retrieves relevant information from an indexed knowledge base, applies role-based access control (RBAC), generates evidence-grounded answers, and displays traceable citations.

## Features

- **Hybrid retrieval:** Combines dense vector search and BM25 keyword search with reciprocal rank fusion.
- **Role-based access control:** Supports `employee`, `it_support`, and `security_admin` roles.
- **Document filtering:** Filter answers by category, source, version, and active/superseded status.
- **Traceable citations:** Responses include source names, chunk IDs, categories, versions, effective dates, and relevance scores.
- **Prompt-injection protection:** Detects suspicious instructions and flags potentially unsafe questions.
- **Abstention:** The system avoids unsupported answers when it cannot find sufficient evidence.
- **Document upload:** Authorized IT Support and Security Admin users can upload and index documents.
- **Evaluation dashboard:** Compares dense, BM25, and hybrid retrieval metrics.
- **Multiple document formats:** Supports PDF, DOCX, Markdown, TXT, and CSV files.

## Technology Stack

- Python
- FastAPI and Uvicorn
- Streamlit
- LangChain
- ChromaDB
- Hugging Face sentence-transformers
- BM25
- OpenAI API
- Pydantic

## Project Structure

```text
Project/
|-- app.py                    # Streamlit frontend
|-- requirements.txt          # Python dependencies
|-- .env.example              # Example environment configuration
|-- data/
|   |-- raw/                  # Source knowledge-base documents
|   `-- metadata.json         # Document metadata and access levels
|-- src/
|   |-- api.py                # FastAPI application and endpoints
|   |-- config.py             # Environment settings
|   |-- ingestion.py          # Document loading and chunking
|   |-- rag_pipeline.py       # Retrieval and answer generation pipeline
|   |-- retrieval.py          # Dense, BM25, and hybrid retrieval
|   |-- security.py           # RBAC and prompt-injection checks
|   |-- vector_store.py       # ChromaDB storage and synchronization
|   `-- models.py             # Pydantic request and response models
|-- scripts/
|   `-- generate_dataset.py   # Generate the example knowledge-base documents
|-- evaluation/
|   |-- build_eval_dataset.py # Build the 60-question evaluation dataset
|   |-- run_chunking_eval.py  # Compare chunking configurations
|   |-- run_retrieval_eval.py # Evaluate retrieval modes
|   `-- reports/              # Generated evaluation reports
|-- storage/
|   `-- chroma_db/            # Persistent vector database
`-- tests/                    # API, RAG, and Streamlit tests
```

## Requirements

- Windows 10 or 11
- Python 3.10 or later
- An OpenAI API key for generated LLM answers

The OpenAI key is optional for starting and testing the application. Retrieval and health features can work without it, but the `/ask` endpoint will return HTTP 503 when an answer-generation request requires the API key.

## Setup

Open PowerShell and move into the project directory:

```powershell
cd "F:\PSEB\AI-Engineering-bootcamp\Week-6\Project"
```

Create a virtual environment:

```powershell
py -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks scripts, allow activation for the current process:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Environment Configuration

Create the application configuration file:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and add a valid OpenAI API key:

```env
OPENAI_API_KEY=your_actual_openai_api_key
OPENAI_MODEL=gpt-4o-mini
OPENAI_TEMPERATURE=0.0
OPENAI_TIMEOUT_SECONDS=30

EMBEDDING_MODEL_NAME=BAAI/bge-small-en-v1.5
EMBEDDING_DEVICE=cpu

CHROMA_PERSIST_DIR=storage/chroma_db
CHROMA_COLLECTION_NAME=it_secops_docs
INDEX_MANIFEST_PATH=storage/index_manifest.json
DATA_DIR=data/raw
METADATA_PATH=data/metadata.json
EVAL_REPORT_PATH=evaluation/reports/latest_metrics.json

CHUNK_SIZE=600
CHUNK_OVERLAP=100

DEFAULT_RETRIEVAL_MODE=hybrid
DEFAULT_TOP_K=5
MIN_RELEVANCE_THRESHOLD=0.25
RRF_K=60

API_BASE_URL=http://127.0.0.1:8000
```

Never commit a real API key to Git.

## Build the Knowledge Base

The project may already include documents and a persistent vector database. To recreate the sample 30-document knowledge base:

```powershell
python scripts\generate_dataset.py
```

The backend indexes documents automatically from `data/raw` when it starts.

## Run the Backend

Start the FastAPI server in the first terminal:

```powershell
cd "F:\PSEB\AI-Engineering-bootcamp\Week-6\Project"
.\.venv\Scripts\Activate.ps1
python -m uvicorn src.api:app --reload --host 127.0.0.1 --port 8000
```

Open:

- API: http://127.0.0.1:8000
- Interactive API documentation: http://127.0.0.1:8000/docs
- Health endpoint: http://127.0.0.1:8000/health

## Run the Frontend

Keep the backend running and open a second terminal:

```powershell
cd "F:\PSEB\AI-Engineering-bootcamp\Week-6\Project"
.\.venv\Scripts\Activate.ps1
streamlit run app.py
```

Open the Streamlit application at:

http://localhost:8501

## How to Use the Application

### Ask Assistant

1. Select a role from the sidebar:
   - `employee`
   - `it_support`
   - `security_admin`
2. Select a retrieval mode:
   - `hybrid`
   - `dense`
   - `bm25`
3. Adjust the top-k result count and relevance threshold if needed.
4. Optionally filter by category, source, version, or active documents.
5. Enter a question in the chat box.

Example questions:

```text
How often does AegisTech refresh standard corporate laptops?
What is the maximum VPN session duration on AegisConnect ZTNA?
How do I recover a BitLocker key?
How should a phishing email be reported?
```

The role hierarchy is:

- `employee`: Employee-level documents
- `it_support`: Employee and IT Support documents
- `security_admin`: Employee, IT Support, and Security Admin documents

Restricted documents are not retrieved for unauthorized roles.

### Authorized Sources

Use the **Authorized Sources** view to list documents available to the selected role.

### Upload a Document

The backend allows document uploads from `it_support` and `security_admin` roles.

1. Open **Upload Document**.
2. Select a PDF, DOCX, MD, TXT, or CSV file.
3. Enter the category, version, effective date, access level, and optional title.
4. Submit the form.

The backend validates the file type and size before indexing it. The maximum upload size is 10 MB.

### Evaluation Metrics

Open **Evaluation Metrics** to view the latest results for dense, BM25, and hybrid retrieval.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Check application and vector-store status |
| POST | `/ask` | Ask a question and receive an answer with citations |
| GET | `/sources` | List sources authorized for a role |
| POST | `/upload` | Upload and index an authorized document |
| GET | `/metrics` | Read the latest evaluation metrics |

Interactive request and response schemas are available at http://127.0.0.1:8000/docs.

## Evaluation

Build or rebuild the independent 60-question evaluation dataset:

```powershell
python evaluation\build_eval_dataset.py
```

Compare chunking configurations:

```powershell
python evaluation\run_chunking_eval.py
```

Run the retrieval and RAG evaluation:

```powershell
python evaluation\run_retrieval_eval.py
```

The latest report is saved to:

```text
evaluation/reports/latest_metrics.json
```

## Run Tests

Run the complete test suite:

```powershell
python -m pytest
```

Run the Streamlit smoke test:

```powershell
python -m pytest tests\test_streamlit_app.py
```

## Troubleshooting

### Backend is unreachable

- Make sure the FastAPI terminal is running.
- Use http://127.0.0.1:8000/health to verify the backend.
- Confirm that port `8000` is not already in use.

### Frontend reports that the backend is offline

- Check `API_BASE_URL` in `.env`.
- It should be `http://127.0.0.1:8000`.
- Restart Streamlit after changing `.env`.

### OpenAI returns HTTP 503

- Confirm that `OPENAI_API_KEY` contains a valid key.
- Confirm that the key does not remain set to `your_openai_api_key_here`.
- Restart the backend after changing `.env`.

### No documents are indexed

- Confirm that `data/raw` contains documents.
- Confirm that `data/metadata.json` includes matching source entries.
- Restart the backend so startup synchronization runs.
- Regenerate the sample dataset with `python scripts\generate_dataset.py`.

### PowerShell virtual-environment activation is blocked

Run this in the PowerShell session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```
