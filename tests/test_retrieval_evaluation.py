"""Offline retrieval checks using a synthetic repository with known evidence."""

import pytest

from backend.ingest import split
from backend.search import retrieve


FILES = {
    "auth/service.py": (
        "def authenticate_user(email, password):\n"
        "    return verify_password(email, password)\n\n"
        "def reset_password(email):\n"
        "    return send_reset_link(email)"
    ),
    "agents/provider.py": (
        "def generate_report(prompt):\n"
        "    try:\n"
        "        return groq(prompt)\n"
        "    except TimeoutError:\n"
        "        return backup_provider(prompt)"
    ),
    "tests/test_provider.py": (
        "def test_groq_timeout():\n"
        "    assert generate_report('demo') == 'backup'"
    ),
    "frontend/profile.js": "function loadProfileSettings() { return fetch('/profile'); }",
    "Dockerfile": 'FROM python:3.12-slim\nCMD ["uvicorn", "api:app"]',
}


@pytest.fixture(scope="module")
def chunks():
    return [row for path, code in FILES.items() for row in split(path, code)]


@pytest.mark.parametrize(
    "question,path,line",
    [
        ("Where is authenticate_user defined?", "auth/service.py", 2),
        ("How does reset_password send a link?", "auth/service.py", 5),
        ("Which backup_provider handles a Groq TimeoutError?", "agents/provider.py", 5),
        ("Which tests cover Groq timeout?", "tests/test_provider.py", 2),
        ("Where are profile settings loaded?", "frontend/profile.js", 1),
        ("Where does Dockerfile start uvicorn?", "Dockerfile", 2),
    ],
)
def test_first_result_contains_expected_line(chunks, question, path, line):
    hits = retrieve(chunks, question, previous="")
    assert hits, question
    first = hits[0]
    assert first["path"] == path
    assert first["start"] <= line <= first["end"]
    assert FILES[path].splitlines()[line - 1] in first["code"].splitlines()


def test_unrelated_follow_up_does_not_reuse_previous_evidence(chunks):
    previous = "Where is authenticate_user defined?"
    assert retrieve(chunks, previous, previous="")
    assert retrieve(chunks, "Which Kafka topics exist?", previous=previous) == []
