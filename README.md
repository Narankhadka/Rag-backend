# Conversational RAG Backend

A FastAPI backend for document ingestion, conversational
retrieval-augmented generation (RAG), and interview booking.

The application processes PDF and TXT documents, generates
embeddings, retrieves relevant document chunks, and answers
questions using a locally hosted language model.

It also supports multi-turn interview booking through the
same conversational endpoint.

## Features

### Document ingestion

- PDF and UTF-8 TXT file uploads
- File extension and content validation
- Fixed-size and recursive text chunking
- Configurable chunk size and overlap at the service level
- Batch embedding generation
- Persistent vector storage in Qdrant
- Document metadata storage in PostgreSQL

### Conversational RAG

- Custom retrieval and generation pipeline
- Semantic search using cosine similarity
- Conversation history stored in Redis
- Context-aware follow-up questions
- Optional document-specific retrieval
- Source references in generated responses
- Fallback responses when supporting evidence is unavailable

### Interview booking

- LLM-based intent detection and structured information extraction
- Multi-turn collection of candidate details
- Email, date and time validation
- Explicit confirmation before database insertion
- Duplicate time-slot prevention
- Cancellation of pending booking requests
- PostgreSQL persistence

## Technology stack

| Component | Technology |
|---|---|
| Language | Python 3.13 |
| API framework | FastAPI |
| Dependency management | uv |
| Relational database | PostgreSQL 17 |
| ORM | SQLAlchemy Async |
| Database migrations | Alembic |
| Vector database | Qdrant |
| Conversation memory | Redis |
| Model runtime | Ollama |
| Embedding model | nomic-embed-text |
| Language model | Qwen3 4B Instruct |
| PDF extraction | PyMuPDF |
| Testing | pytest |
| Infrastructure | Docker Compose |

## Architecture

### Document ingestion pipeline

```text
PDF / TXT upload
       |
       v
File validation
       |
       v
Text extraction
       |
       v
Fixed-size or recursive chunking
       |
       v
Batch embedding generation
       |
       v
PostgreSQL document metadata
       |
       v
Qdrant vector storage
       |
       v
Document marked ready
```

### Conversational pipeline

```text
User message
      |
      v
Redis session history
      |
      v
LLM intent detection
      |
      +------------------------+
      |                        |
      v                        v
Document question       Interview booking
      |                        |
      v                        v
Query embedding         Extract candidate details
      |                        |
      v                        v
Qdrant search           Validate information
      |                        |
      v                        v
Grounded LLM answer     Request confirmation
      |                        |
      v                        v
Answer and sources      PostgreSQL insertion
      |                        |
      +-----------+------------+
                  |
                  v
          Update Redis state
```

## Project structure

```text
app/
├── api/
│   ├── document.py
│   └── chat.py
├── services/
│   ├── text_extraction.py
│   ├── chunking.py
│   ├── embeddings.py
│   ├── vector_store.py
│   ├── ingestion.py
│   ├── llm.py
│   ├── chat.py
│   └── booking.py
├── config.py
├── database.py
├── models.py
└── main.py

migrations/
tests/
compose.yaml
alembic.ini
pyproject.toml
uv.lock
.env.example
```

## Prerequisites

- Python 3.13
- uv
- Docker and Docker Compose
- Ollama
- Git
- OpenSSL for the optional password generation command

The FastAPI application and Ollama run on the host machine.
PostgreSQL, Redis and Qdrant run in Docker containers.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Narankhadka/Rag-backend.git
cd Rag-backend
```

### 2. Install dependencies

```bash
uv sync --locked --python 3.13
```

### 3. Configure environment variables

Create a local environment file from the supplied template.

```bash
cp -n .env.example .env
```

Set a strong password for `POSTGRES_PASSWORD` before starting
PostgreSQL.

A random password can be generated locally using the following
command.

```bash
openssl rand -hex 24
```

Keep `.env` private and exclude it from version control.

### 4. Start infrastructure services

```bash
docker compose up -d --wait
docker compose ps
```

| Service | Default port |
|---|---|
| PostgreSQL | 5432 |
| Redis | 6379 |
| Qdrant REST API | 6333 |
| Ollama | 11434 |
| FastAPI | 8000 |

PostgreSQL and Qdrant use named Docker volumes for persistence.

### 5. Download the AI models

Make sure Ollama is running.

```bash
ollama pull nomic-embed-text
ollama pull qwen3:4b-instruct-2507-q4_K_M
ollama list
```

The application uses local inference and requires no paid
LLM API key.

### 6. Apply database migrations

```bash
uv run alembic upgrade head
uv run alembic current
```

### 7. Start the API

```bash
uv run python -m uvicorn app.main:app --reload
```

Interactive API documentation is available at:

- [Swagger UI](http://127.0.0.1:8000/docs)
- [ReDoc](http://127.0.0.1:8000/redoc)

## API reference

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/documents/upload` | Upload and process a document |
| POST | `/api/chat` | Ask questions or book an interview |

## 1. Upload a document

**POST** `/api/documents/upload`

Content type: `multipart/form-data`

| Field | Type | Required | Description |
|---|---|---|---|
| file | File | Yes | PDF or TXT document |
| strategy | String | No | `fixed` or `recursive` |

The default strategy is `fixed`.

### Example request

```bash
curl -X POST http://127.0.0.1:8000/api/documents/upload \
  -F "file=@policy.txt" \
  -F "strategy=recursive"
```

For a quick example without creating a local file:

```bash
printf '%s' 'Employees get 20 days of paid leave.' | \
curl -sS http://127.0.0.1:8000/api/documents/upload \
  -F 'file=@-;filename=policy.txt;type=text/plain' \
  -F 'strategy=recursive'
```

### Example response

```json
{
  "filename": "policy.txt",
  "content_type": "text/plain",
  "text_length": 36,
  "strategy": "recursive",
  "chunk_count": 1,
  "document_id": "7ac47b78-1189-4b49-aada-e0f6485997af",
  "status": "ready"
}
```

Save the returned document ID for document-specific questions.

### Chunking strategies

| Strategy | Behaviour |
|---|---|
| Fixed-size | Splits text into character windows with overlap |
| Recursive | Prioritizes paragraph, newline, sentence and word boundaries |

Default chunk size is 500 characters with a 50-character overlap.

Both strategies are implemented using Python.

## 2. Conversational RAG

**POST** `/api/chat`

Content type: `application/json`

| Field | Type | Required | Description |
|---|---|---|---|
| message | String | Yes | User message |
| session_id | UUID | No | Existing conversation identifier |
| document_id | UUID | No | Restrict retrieval to a specific document |

A new session ID is generated when one is omitted.

### Example request

```bash
curl -X POST http://127.0.0.1:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"How many paid leave days do employees get?"}'
```

### Example response

```json
{
  "session_id": "acc3873a-4e7b-47b6-860a-f0d79a575b7c",
  "answer": "20 days",
  "sources": [
    {
      "document_id": "7ac47b78-1189-4b49-aada-e0f6485997af",
      "filename": "policy.txt",
      "chunk_index": 0
    }
  ]
}
```

Generated wording may vary.

### Follow-up question

Reuse the session ID returned by the previous request.
The UUIDs shown here are illustrative.

```json
{
  "session_id": "acc3873a-4e7b-47b6-860a-f0d79a575b7c",
  "message": "Are those days paid?"
}
```

### Document-specific retrieval

Use the actual document ID returned by the upload endpoint.

```json
{
  "message": "What is the annual leave policy?",
  "document_id": "7ac47b78-1189-4b49-aada-e0f6485997af"
}
```

## 3. Interview booking

Interview booking uses the same `/api/chat` endpoint.

The chatbot collects:

- Full name
- Email address
- Interview date
- Interview time

### Example conversation

| Speaker | Message |
|---|---|
| User | I want to book an interview. |
| Assistant | Please provide your full name, email, date and time. |
| User | My name is Test User and my email is test@example.com. |
| Assistant | Please provide date and time. |
| User | Tomorrow at 2 PM. |
| Assistant | Displays booking details and requests confirmation. |
| User | CONFIRM |
| Assistant | Returns the booking reference after successful storage. |

Reuse the same `session_id` throughout the conversation.

Booking times use the `Asia/Kathmandu` timezone.

Supported date inputs include `today`, `tomorrow` and
`YYYY-MM-DD`. Times can be supplied as `14:00` or `2 PM`.

### Booking rules

- Invalid email addresses are rejected.
- Past interview times are rejected.
- Missing details are collected across conversation turns.
- `CONFIRM` is required before saving a booking.
- `CANCEL` discards a pending booking.
- A database uniqueness constraint prevents two bookings
  at the same starting time.

## Implementation decisions

### Embeddings and vector search

The application uses `nomic-embed-text` to generate
768-dimensional embeddings.

Document chunks use the `search_document:` prefix.
Questions use the `search_query:` prefix.

Qdrant stores vectors with document identifiers, chunk indexes
and original chunk text. Retrieval uses cosine similarity and
returns up to three matching chunks by default.

The PostgreSQL document ID links metadata to Qdrant payloads.
Retrieval is restricted to documents marked as ready.

### Conversation memory

Redis stores session-specific conversation history and
incomplete booking details.

- Session TTL of 3,600 seconds
- Last four question-answer pairs retained
- Separate state for each session ID
- Per-session locking to prevent conflicting concurrent updates

### Database design

| Table | Purpose |
|---|---|
| documents | Document metadata and processing status |
| interviews | Confirmed interview bookings |

SQLAlchemy provides asynchronous database access.
Alembic manages schema changes.

### Custom RAG

The application explicitly performs query preparation,
embedding generation, similarity search, context construction
and LLM response generation.

Pydantic schemas validate structured model responses.

The retrieval pipeline uses Qdrant directly without FAISS,
ChromaDB or RetrievalQAChain.

## Error handling

| HTTP status | Meaning |
|---|---|
| 400 | Empty or unreadable document |
| 409 | Concurrent chat request for the same session |
| 415 | Unsupported file extension |
| 422 | Invalid request fields or chunking strategy |
| 502 | Invalid chat service response |
| 503 | Chat dependency unavailable |

## Testing

Configure `.env` before running the tests.

```bash
uv run python -m pytest -v
```

The test suite covers document validation, PDF extraction,
chunking, embedding service behaviour, vector retrieval,
booking validation and confirmation requirements.

External dependencies are mocked or replaced with in-memory
implementations where appropriate. Live model behaviour can
be checked using the API examples above.

## Known limitations

- Scanned PDFs requiring OCR are unsupported.
- Chunk sizes are measured in characters rather than tokens.
- Local model response time depends on available hardware.
- Conversation state expires after one hour of inactivity.
- PostgreSQL and Qdrant use separate transactions. A partial
  failure can leave orphaned vector points.
- Booking confirmation does not send email or calendar invites.
- The API is intended for local evaluation. Authentication,
  upload size limits and production rate limiting are not included.

## Author

Naran Khadka
