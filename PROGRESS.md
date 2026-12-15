# Implementation record

## Observations and decisions

| Observation | Decision | Remaining check |
|---|---|---|
| Baseline passed 10 tests on Windows. A public repository produced 94 files and 498 chunks. | Keep the local FastAPI and browser workflow. | Repeat on the release build. |
| The initial Groq model returned HTTP 404. The account model list included openai/gpt-oss-20b. | Change the configurable default. Report status codes without returning raw provider responses. | Live authentication query succeeded on the revised prompt. |
| A Groq response drew a broad conclusion about failure handling from a single test. | Downweight tests for runtime queries. Withhold test-only runtime conclusions. | Verify the actual fallback chain on a pinned revision. |
| A test discovery query surfaced AGENTS.md. A fake password caused the entire test module to be skipped. | Use indexed test paths for general test discovery. Construct the fake credential at test runtime. Keep filtering enabled. | Secret scanning still has false positives and false negatives. |

## Repeatable checks

Run the README setup and test commands. Clear chat before each independent question.

| Input | Expected evidence |
|---|---|
| Sample, missing orders | app.py lines 11–17, HTTP 404 |
| Sample, available endpoints | Both route decorators on lines 6 and 11 |
| ZIP of this project, where are the tests? | tests/test_app.py |
| Mock model cites only a test for runtime behavior | Limited evidence |
| Mock provider returns 404 or 429 | Local fallback with safe status and matching request ID |

The revised suite passed 16 tests in Linux. The two warnings came from the AnyIO pytest
plugin and Starlette TestClient. The developer tested live Groq answers in the revised UI. GitHub Actions passed on commit 10ac306 in 29 seconds. Docker and the full revised Windows pytest suite remain unverified. No aggregate retrieval precision or production latency claim is made.

## AI assistance and review

An AI assistant drafted the initial application, proposed fixes, added regression tests,
ran local checks and helped prepare documentation. Rajnish configured the environment,
ran Windows tests, indexed a real repository, diagnosed the unavailable model through
direct API requests and tested the replacement. The generated answer based on a test
was treated as a finding to investigate. Its factual correctness remains unresolved.

AGENTS.md records repeatable rules for changes. Inspect the diff, keep credentials and
private source out of prompts, run targeted tests and check generated claims against
source. A successful HTTP response alone cannot establish that the answer is correct.
