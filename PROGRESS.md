# Checkpoint 1 • local MVP

| Area | Evidence | Next check |
|---|---|---|
| Setup, API, browser | Linux Python 3.12, Chromium sample and citation opened | Run start.cmd on Windows |
| ZIP, filters, chunking, SQLite | Local tests including two separate repositories | Try a sanitized real project |
| GitHub | URL rejection tested | Run an actual public import |
| Search | Sample routes and missing-order examples passed | Compare synonyms and longer files |
| Generation | Mocked valid, empty and out-of-range IDs | Review real Groq responses against source |
| Packaging | Compose and CI definitions written | Build container and inspect first CI run |
| Submission | Local screenshot included | Human review, final README, GitHub and Loom pending |

## Decision and AI log

AI drafted the code, tests, setup and documentation. Human review and edits are pending.
A first test run found that the English stop-word list removed “get”. The fix tags
FastAPI decorators with “route” during retrieval only. The initial test expected
lines 10–16. Numbering the fixture confirmed 11–17, so the assertion was corrected.
Chromium then displayed the original source. These are regression checks, not an accuracy score.

Deferred React to keep one server. Deferred LangGraph because each question has one retrieval
step and one optional model call. Deferred neural embeddings until a comparison shows
where lexical retrieval fails. Revisit if required by the original assessment.

## Candidate review notes to complete personally
- What did you change after tracing a request from app.js to search.py?
- Which question failed on your trading project? Record the expected source and actual result.
- Which AI suggestion did you reject or modify, and what evidence informed that decision?
- Add the commit, test output, model name and demo link after verification.
