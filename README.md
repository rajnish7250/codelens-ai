# CodeLens AI

Ask questions about a public GitHub repository or a local ZIP, then inspect the exact lines behind the answer. CodeLens runs locally with FastAPI and a browser interface. Local search works without an API key. Enable Groq for a written answer with expandable citations.

**Example** · Asking “Where is user authentication implemented?” in the AI Trading Research Agent surfaced `authenticate_user` in `auth/service.py`, lines 28–48.

![Groq answer with the authentication function expanded](docs/authentication.webp)

## Quick start on Windows

Install Python 3.12 or 3.13 with the Windows launcher. If you already downloaded the ZIP, extract it and open CMD in the project folder. Otherwise clone the repository.

```bat
git clone https://github.com/rajnish7250/codelens-ai.git
cd codelens-ai
```

Run `start.cmd` to create a virtual environment, install dependencies, run the tests and start the server. For manual setup, run the following commands one at a time. Use `-3.13` if that is your installed version.

```bat
py -3.12 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
python -m uvicorn backend.main:app --no-access-log
```

1. Open [CodeLens](http://127.0.0.1:8000) and select **Try sample project**.
2. Ask **How are missing orders handled?** Expand `app.py` lines 11–17 to see the HTTP 404.
3. Try **Index GitHub repository** with a public repository URL or **Open local ZIP** with a sanitized archive.

[API documentation](http://127.0.0.1:8000/docs) · [Health check](http://127.0.0.1:8000/api/health) · [Workspace screenshot](docs/workspace.png)

![Local search showing the missing order exception](docs/demo.png)

### Optional Groq answers

Stop the server with Ctrl+C. From the repository root, run

```bat
if not exist .env copy .env.example .env
notepad .env
```

Set `GROQ_API_KEY` locally. The default `GROQ_MODEL` is `openai/gpt-oss-20b`. Choose a JSON-capable model available to your account. Restart the server and select **Use Groq**.

**Privacy** · Groq receives the current question, previous question and selected excerpts including paths. Use only code you have permission to share. Keep credentials out of Git. The health check detects a configured key. A live question verifies generation.

## Architecture

```mermaid
flowchart TD
  A[Sample, GitHub or ZIP] --> B[Filter files and split code]
  B --> C[(SQLite chunks and source lines)]
  D[Browser question] --> E[FastAPI retrieval]
  C --> E
  E --> F[Select up to five excerpts]
  F --> G[Local search results]
  F --> H[Optional Groq generation]
  H --> I[Validate response and source IDs]
  I --> J[Answer or insufficient evidence]
  I -->|Invalid response| G
  G --> K[Browser source viewer]
  J --> K
```

### Retrieval and design decisions

| Decision | Reason and trade-off |
|---|---|
| [FastAPI](backend/main.py) and [plain JavaScript](frontend/app.js) | One server serves the API and UI. This keeps setup small and gives direct control over the citation viewer without a React build. |
| [Python AST and text windows](backend/ingest.py) | Top-level functions and classes retain their decorators so API routes stay with handlers. Long blocks and other text use consecutive windows of up to 35 lines. A split can separate a handler from its error path. |
| [TF-IDF and cosine similarity](backend/search.py) | Sparse vectors match identifiers without downloading an embedding model. Synonyms are harder. Sentence Transformers would be worth testing on questions with little word overlap. |
| SQLite and in-memory ranking | SQLite stores chunks by archive hash. Rebuilding vectors per question keeps the index simple but adds latency. A persistent vector store such as ChromaDB would add another index to maintain. |
| Python service functions | One retrieval step and one optional model call are easy to trace. A graph framework such as LangGraph would be more useful for branching tool workflows. |
| Groq with JSON output | Hosted inference avoids running a model on the laptop. Local search stays available for private code, outages and quota limits. |

The ranker combines current similarity with 25% of the previous question’s similarity. Current similarity must reach 0.055. Test paths receive a 0.35 multiplier for general questions and 1.6 for test questions. General test-location queries can use indexed paths directly. These are heuristics. The five-result cap means even a well-supported list of endpoints or tests can be incomplete.

### Prompt, evidence and troubleshooting

The prompt treats repository content as untrusted data and asks for a short answer with integer source IDs. The backend checks those IDs and attaches original snippets. Empty evidence triggers an abstention. Invalid model output or provider errors return local matches. A valid citation can still support only part of a claim.

Two problems shaped the implementation.

- **A misleading answer about fallback.** An early answer claimed Groq errors always propagated, citing one test. The revised logic downweights tests for runtime questions and withholds answers supported only by tests. In the [follow-up run](docs/limited-evidence.webp), the model reported insufficient evidence. The actual fallback chain still needs verification against a specific revision.
- **A model returned HTTP 404.** The application initially showed a generic fallback. A direct API request returned `model_not_found`. Checking the account’s model list and changing the configured model restored generation. The app now reports provider status separately from the local HTTP result.

For troubleshooting, match the browser’s `X-Request-ID` with the JSON logs. Check the mode, model, citation count and error alongside the request duration. A local HTTP 200 can include fallback results. The application logs omit raw questions, source text and keys.

## Verification

| Check | Observed result |
|---|---|
| Automated suite | 16 passed on Linux with Python 3.12 and two dependency deprecation warnings. Provider responses were mocked. |
| [GitHub Actions](https://github.com/rajnish7250/codelens-ai/actions) | Tests workflow passed for [10ac306](https://github.com/rajnish7250/codelens-ai/commit/10ac306) in 29 seconds. |
| Browser checks | Sample search, ZIP import, citation expansion, path filtering, chat reset and page width at 390 px. |
| Live repository | 94 files and 498 chunks indexed. Authentication took 1.785 s and the [endpoint query](docs/endpoints.webp) took 1.257 s in individual runs. |
| Docker | Compose configuration included. Container startup remains unverified. |

Run `python -m pytest -q` to repeat the automated checks. The suite covers line offsets, archive filtering, repository isolation, ranking, invalid citations and provider errors. These examples do not establish overall accuracy or average latency.

### Optional Docker setup

From the project root run `docker compose up --build`. Open [the app](http://127.0.0.1:8000). Run `docker compose down` to stop it. The named volume retains the index.

## Engineering standards and AI assistance

Pydantic validates question input. Database queries use parameters. The browser renders source as text. The [CI workflow](.github/workflows/ci.yml) runs pytest on pushes and pull requests. Load tests, distributed tracing and automated deployment were deferred for this single-user build.

An AI coding assistant drafted application code, tests and documentation and helped investigate failures. The developer ran the app on Windows, tested it on a real repository, checked provider responses and compared generated claims with the cited code. The test-only fallback answer became a regression case. [AGENTS.md](AGENTS.md) records the working rules for future changes. Keep changes small, inspect diffs, protect credentials and verify claims against source. See the [development record](PROGRESS.md) for repeatable checks.

## Limits and next steps

- This is a local, single-user tool. Archive hashes separate indexes but provide no access control. SQLite stores plaintext. Stop the native server and remove `index.db` to erase **all** native indexes. Chat history stays in the browser’s memory.
- Imports are limited to 8 MB compressed, 20 MB expanded, 2,000 entries, 150 KB per file and 2,500 chunks. Windows over 4,000 characters are skipped. Hidden paths including `.github`, generated folders, some secret patterns and non-UTF-8 files are filtered. Filtering can miss secrets or exclude valid files.
- Only the previous question contributes to follow-ups. Clear chat for independent comparisons. The next experiment would compare top-five source coverage and latency on labeled questions across two pinned repositories, then evaluate hybrid retrieval and caller expansion.

### Production plan on AWS

Before exposing the service, add authentication, repository-level authorization, rate limits and retention rules. Enforce ownership on every lookup. Put FastAPI on ECS behind an HTTPS load balancer. Store approved uploads in encrypted S3 and queue imports through SQS to isolated workers. Move shared metadata to RDS PostgreSQL and evaluate pgvector if dense retrieval improves coverage. Use Secrets Manager for keys and CloudWatch for request latency, queue depth, fallback rates and alerts. Load-test concurrent imports and verify tenant isolation before rollout.
