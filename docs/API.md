# CodeLens AI API guide

Use these requests to isolate an indexing, search or provider issue without opening the chat UI. Follow the [setup instructions](../README.md), start the server and open a second Windows CMD window. The local API has no authentication. Keep it on localhost.

```bat
set "BASE=http://127.0.0.1:8000"
curl.exe -sS "%BASE%/api/health"
```

```json
{
  "status": "ok",
  "model": "openai/gpt-oss-20b",
  "groq": false
}
```

A true `groq` value means a key is configured. Only a successful generated answer confirms that the model is accessible.

## 1. Index a repository

Start with the built-in sample. It needs no external network access.

```bat
curl.exe -sS -X POST "%BASE%/api/index/sample"
```

```json
{
  "repo": "25377432fc269afbcad121f1f3759e4d7216251eb0f03ae6e37e9d83cadb1efb",
  "files": [
    "README.md",
    "app.py"
  ],
  "chunks": 4,
  "cached": false
}
```

Copy the returned `repo` value into the next command. It is a SHA-256 hash of the archive bytes. Your hash may differ. A repeat import of identical bytes returns `cached: true`.

```bat
set "REPO=REPLACE_WITH_YOUR_RETURNED_HASH"
```

Two other import options use raw request bodies. Replace the example URL or local path and update REPO with the new response.

```bat
curl.exe -sS -H "Content-Type: text/plain" --data-binary "https://github.com/owner/repository" "%BASE%/api/index/github"
curl.exe -sS -H "Content-Type: application/zip" --data-binary "@C:\Projects\sample.zip" "%BASE%/api/index/zip"
```

The ZIP endpoint expects the file bytes directly, without a multipart wrapper. Use sanitized archives only.

## 2. Ask a question

```bat
curl.exe -i -H "Content-Type: application/json" --data "{\"repo\":\"%REPO%\",\"question\":\"How are missing orders handled?\",\"generate\":false}" "%BASE%/api/ask"
```

The sample response body below comes from a local FastAPI test client run. Check the first excerpt against [sample/app.py](../sample/app.py). Line numbers start at one and include both endpoints.

```json
{
  "answer": "Found 2 matching excerpt(s). Open a reference to inspect the code.",
  "sources": [
    {
      "path": "app.py",
      "start": 11,
      "end": 17,
      "code": "@app.get(\"/orders/{order_id}\")\ndef get_order(order_id: int):\n    \"\"\"Return an order or raise a 404 error for missing orders.\"\"\"\n    orders = {1: \"shipped\"}\n    if order_id not in orders:\n        raise HTTPException(404, \"Order not found\")\n    return {\"status\": orders[order_id]}"
    },
    {
      "path": "README.md",
      "start": 1,
      "end": 1,
      "code": "The sample Orders API stores orders in memory. Run uvicorn app:app from the sample folder."
    }
  ],
  "mode": "Local search"
}
```

| Field | Meaning |
|---|---|
| repo | Required. Use the 64-character lowercase hash returned by indexing. |
| question | Required. Up to 800 characters with at least one non-whitespace character. |
| previous | Optional previous question, up to 800 characters. Omit for independent searches. |
| generate | Defaults to false. Set true only if the question, previous question and selected source excerpts may be sent to Groq. Keep the key on the server. |

## 3. Diagnose unexpected results

Copy the `X-Request-ID` response header from the curl output and find the same value in the server logs. Check both the HTTP status and the response mode.

| Result | Next check |
|---|---|
| 200 Local search | Inspect the returned source paths and line ranges before enabling generation. |
| 200 No match or Limited evidence | Try a specific function name. Runtime claims supported only by tests may be withheld. |
| 200 Groq | Check the answer and sources. Empty sources can indicate insufficient evidence. |
| 200 Local fallback | Read the safe error field. A provider 404 can indicate an unavailable model. A 429 indicates rate limiting. |
| 400 | Check import format and repository limits, or server key configuration for generated queries. |
| 404 on /api/ask | Reindex the archive and use the returned ID in the same server instance. |
| 413 | Reduce the upload below 8 MB. |
| 422 | Check the JSON fields, hash format and question length. |
| 502 on GitHub import | Check public repository access and network connectivity. |

[Interactive API documentation](http://127.0.0.1:8000/docs) is available while the server runs.
