# CodeLens AI
Local code search and optional conversational RAG for small repositories.
See [progress and decisions](PROGRESS.md).

## Windows CMD
Extract the folder first. Install Python 3.12 or 3.13 with the Windows launcher. Substitute -3.13 below if needed.
Open CMD inside codelens-ai and run start.cmd. It installs dependencies in a virtual
environment, runs the tests and starts the server. For manual setup instead run

```bat
py -3.12 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
python -m uvicorn backend.main:app --no-access-log
```

Open http://127.0.0.1:8000 and select **Try sample project**.
Ask “How are missing orders handled?” Open app.py lines 11–17 and check the 404.
Next try “What API endpoints are available?” Compare both decorators with sample/app.py.
Use Clear chat to reset history. Stop the server with Ctrl+C.
API docs are at /docs. Run `code .` to open the extracted folder in VS Code.

![Repository workspace](docs/workspace.png)

![Local sample search with an expanded citation](docs/demo.png)

## Enable generated answers
Local mode returns ranked excerpts only. For prose answers, stop the server.
If .env does not already exist run `copy .env.example .env`, then `notepad .env`.
Enter your own Groq key locally and select an available chat model supporting JSON output.
Restart the server and tick **Use Groq**. The default is openai/gpt-oss-20b. Check availability for your account.
Check the key, quota, network and model if the result says Local fallback.
Only use sanitized code you have permission to share. Questions, previous question and
selected source excerpts leave your computer when Groq is enabled. Never commit .env.

## How a question travels

```mermaid
flowchart TD
  A[Sample, ZIP or public GitHub] --> B[Filter files and split source]
  B --> C[(SQLite chunks by archive hash)]
  D[Browser question] --> E[FastAPI retrieval]
  C --> E
  E --> F[Rank up to five excerpts]
  F --> G[Local results]
  F --> H[Optional Groq JSON response]
  H --> I[Validate IDs]
  I --> J[Browser source viewer]
  G --> J
```

- frontend/app.js uses the same origin as FastAPI. Plain JavaScript avoids a Node build.
  Streamlit would simplify Python-only UI work but gives less direct control over the chat.
- backend/ingest.py reads archives in memory without running or extracting code. GitHub
  uses the default branch via codeload. Identical archive bytes reuse the SQLite index.
  Python AST boundaries include decorators. Long blocks and other text use consecutive
  35-line windows. Lines are one-based and inclusive. Windows over 4000 characters are skipped.
- backend/search.py builds sparse TF-IDF vectors per request. Normalized dot products
  measure cosine similarity. A previous question adds 25% ranking weight, but a hit still
  needs current similarity of 0.055. These are provisional settings. Test paths get a 0.35 multiplier by default and 1.6 for
  test-related queries. General requests such as “Where are the tests?” list up to five
  distinct matching paths. The heuristic can miss unusual layouts. Identifiers work
  well for exact lookup. Synonyms and pronoun-only follow-ups may fail. Sentence Transformers
  and ChromaDB are future comparison options. No dense embeddings are shipped.
- Groq is familiar and avoids running a model locally. A local model would improve privacy
  at a memory cost. The prompt labels source as untrusted. No tools execute. The server
  maps model IDs to actual excerpts. Invalid IDs cause local fallback. No matches or empty
  evidence produce an explicit abstention. Runtime answers citing tests alone are withheld. Valid IDs cannot prove every claim is accurate.
- backend/main.py records request ID, method, status and elapsed milliseconds as JSON.
  Match X-Request-ID to the terminal. Browser timing includes network overhead.

## Boundaries
Local single-user use only. Archive hash isolation is not access control. Repository
contents persist in plaintext in index.db. Stop the server and remove that file to
clear all local indexes. Chat is browser memory only. Do not expose the port publicly.
Filter rules skip hidden paths (including .github), common generated directories, some
secret patterns and non-UTF-8 files. They can miss secrets. Review ZIP contents yourself.
Limits are 8 MB compressed, 20 MB expanded, 2000 entries, 150 KB per file and 2500 chunks.
Supported formats include Python, JS/TS, Java, Go, SQL, Markdown, YAML, JSON, Dockerfile
and others listed in backend/ingest.py. Use a smaller ZIP if a public import fails.

## Verification
Run `python -m pytest -q` after installing both requirements files.
16 tests passed on Linux with Python 3.12 and two dependency deprecation warnings.
Tests cover route retrieval, exact offsets, filters, duplicate indexing, isolation,
answer validation, ranking and mocked provider failures. Chromium checks exercised
the sample, ZIP upload, source expansion, path filter, chat reset and a 390 px viewport.
These checks do not measure general answer accuracy. See [observations](PROGRESS.md).

## Docker and CI
Use `docker compose up --build` from the repository root with Docker Compose available.
Open http://127.0.0.1:8000. Stop with `docker compose down`. The volume retains indexes.
The GitHub workflow runs pytest on push and pull request. Docker and hosted CI have
not been verified for this build.

## Engineering trade-offs
- The primary failure observed during development was a response about provider failures
  supported by only one test. A test may configure a mock or exercise just one branch.
  Ranking by file type and checking cited evidence address that specific failure.
  The model may still misinterpret an implementation. Expand the reference to verify it.
- SQLite stores original chunks. The in-memory TF-IDF matrix avoids a model download and
  separate vector service. Rebuilding it on each question trades latency for simple
  invalidation. A labeled retrieval comparison should precede adding dense search.
- The request has one retrieval stage and an optional generation call. Ordinary Python
  keeps this flow traceable without a graph framework. Only the previous question
  influences follow-ups. Clear chat to start independent comparisons.
- A provider 404 during development showed why generation needs its own diagnostics.
  The replacement model appeared in the account listing and a live response succeeded
  on the earlier build. HTTP status, answer mode and citation count now help distinguish
  provider failure from an empty result even when the API returns 200.
- Pydantic validates requests, SQL uses parameters, the browser renders source as text
  and tests replace external generation calls. Release automation, distributed tracing,
  full language parsers and load testing are deferred for this local assessment.

## Next engineering steps
First evaluate retrieval on labeled questions across two repositories. Compare top-five
source coverage and latency before changing retrieval. Add semantic search if justified.
For AWS, add authentication, per-user permissions, retention and rate limits before
publishing. Use ECS behind an HTTPS load balancer, S3 for sanitized archives, SQS workers
for large imports, RDS PostgreSQL with pgvector for shared indexes, Secrets Manager for keys
and CloudWatch for logs. Enforce tenant boundaries on every lookup, apply per-user quotas and run imports in isolated workers. Store provider credentials outside images. See AGENTS.md for change conventions and PROGRESS.md for AI
assistance, review prompts and remaining demo work. 
