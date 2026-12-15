import hashlib
import io
import json
import os
import sqlite3
import time
from contextvars import ContextVar
import uuid
import zipfile
from contextlib import closing
from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from .ingest import LIMIT, files, github, split
from .search import MODEL, answer

load_dotenv()
ROOT = Path(__file__).resolve().parents[1]
DB = os.getenv("DB_PATH", "index.db")
request_id = ContextVar("request_id", default="")
app = FastAPI(title="CodeLens AI")


@app.middleware("http")
async def trace(request: Request, call_next):
    rid = uuid.uuid4().hex
    request_id.set(rid)
    start = time.monotonic()
    try:
        response = await call_next(request)
    except Exception:
        response = JSONResponse({"detail": "Processing failed. Check the archive or server."}, 500)
    response.headers["X-Request-ID"] = rid
    print(json.dumps(dict(request_id=rid, method=request.method, status=response.status_code,
                          ms=round((time.monotonic()-start)*1000))), flush=True)
    return response


@app.get("/api/health")
def health():
    return dict(status="ok", model=MODEL, groq=bool(os.getenv("GROQ_API_KEY")))


def connect():
    db = sqlite3.connect(DB)
    db.execute("CREATE TABLE IF NOT EXISTS repos(id TEXT PRIMARY KEY, chunks TEXT)")
    return db


def index(kind, body):
    if kind == "sample":
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for path in sorted((ROOT / "sample").glob("*")):
                if path.is_file():
                    z.writestr(zipfile.ZipInfo(path.name), path.read_bytes())
        body = buf.getvalue()
    elif kind == "github":
        body = github(body.decode())
    elif kind != "zip":
        raise ValueError()
    key = hashlib.sha256(body).hexdigest()
    with closing(connect()) as db:
        old = db.execute("SELECT chunks FROM repos WHERE id=?", (key,)).fetchone()
        if old:
            rows = json.loads(old[0])
        else:
            rows = []
            for path, text in files(body):
                for row in split(path, text):
                    rows.append(row)
                    if len(rows) > 2500:
                        raise ValueError()
            if not rows:
                raise ValueError()
            db.execute("INSERT OR IGNORE INTO repos VALUES (?,?)", (key, json.dumps(rows)))
            db.commit()
    return dict(repo=key, files=sorted({r["path"] for r in rows}), chunks=len(rows), cached=bool(old))


@app.post("/api/index/{kind}")
async def ingest(kind: str, request: Request):
    body = bytearray()
    async for part in request.stream():
        body.extend(part)
        if len(body) > LIMIT:
            return JSONResponse({"detail": "Archive exceeds 8 MB"}, 413)
    try:
        return await run_in_threadpool(index, kind, bytes(body))
    except httpx.HTTPError:
        return JSONResponse({"detail": "Check public GitHub URL and connectivity."}, 502)
    except (zipfile.BadZipFile, ValueError, RuntimeError, NotImplementedError):
        return JSONResponse({"detail": "Invalid input, unsupported files or repository limit exceeded."}, 400)


class Query(BaseModel):
    repo: str = Field(pattern="^[a-f0-9]{64}$")
    question: str = Field(min_length=1, max_length=800, pattern=r"\S")
    previous: str = Field(default="", max_length=800)
    generate: bool = False


@app.post("/api/ask")
def ask(query: Query):
    with closing(connect()) as db:
        row = db.execute("SELECT chunks FROM repos WHERE id=?", (query.repo,)).fetchone()
    if not row:
        return JSONResponse({"detail": "Index the repository first."}, 404)
    try:
        result = answer(json.loads(row[0]), query.question, query.previous, query.generate)
        print(json.dumps(dict(request_id=request_id.get(), event="answer", mode=result["mode"],
                              model=MODEL if query.generate else None, citations=len(result["sources"]),
                              error=result.get("error"))), flush=True)
        return result
    except ValueError:
        return JSONResponse({"detail": "Check Groq configuration."}, 400)


app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True))
