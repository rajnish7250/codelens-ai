import io
import json
import zipfile

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import main
from backend.ingest import split


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', str(tmp_path / 'test.db'))
    monkeypatch.delenv('GROQ_API_KEY', raising=False)
    return TestClient(main.app)


def archive(**files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        for name, text in files.items():
            z.writestr(name, text)
    return buf.getvalue()


def sample(client):
    return client.post('/api/index/sample').json()['repo']


def ask(client, repo, question, generate=False):
    return client.post('/api/ask', json=dict(repo=repo, question=question, generate=generate))


def test_health(client):
    assert client.get('/api/health').json() == {'status': 'ok', 'groq': False}
    assert client.get('/').headers['x-request-id']


def test_duplicate(client):
    sample(client)
    assert client.post('/api/index/sample').json()['cached']


def test_citations(client):
    result = ask(client, sample(client), 'How are missing orders handled?').json()
    hit = result['sources'][0]
    assert hit['path'] == 'app.py'
    assert (hit['start'], hit['end']) == (11, 17)
    assert 'HTTPException(404' in hit['code']


def test_endpoints(client):
    hits = ask(client, sample(client), 'What API endpoints are available?').json()['sources']
    assert {r['start'] for r in hits} >= {6, 11}


def test_exclusions_and_isolation(client):
    sample(client)
    data = archive(**{'a.py': 'tomato = 1', '.env': 'orders', '../escape.py': 'orders',
                      'credentials.json': 'orders', 'binary.py': b'\x00',
                      'x.py': 'password = "fake"', 'node_modules/y.js': 'orders'})
    result = client.post('/api/index/zip', content=data).json()
    assert result['files'] == ['a.py']
    assert not ask(client, result['repo'], 'orders').json()['sources']


def test_invalid(client):
    assert client.post('/api/index/github', content='https://example.org/a/b').status_code == 400
    assert client.post('/api/index/zip', content=b'broken').status_code == 400
    assert ask(client, sample(client), ' ').status_code == 422


def test_fallback_chunk():
    assert list(split('bad.py', 'def broken(\n' * 36))[1]['start'] == 36


@pytest.mark.parametrize('ids, mode', [([1], 'Groq'), ([99], 'Local fallback'), ([], 'Groq')])
def test_model(client, monkeypatch, ids, mode):
    monkeypatch.setenv('GROQ_API_KEY', 'test-only')

    def fake(url, **kwargs):
        msg = json.dumps(dict(answer='Order lookup', sources=ids))
        return httpx.Response(200, request=httpx.Request('POST', url),
                              json={'choices': [{'message': {'content': msg}}]})

    monkeypatch.setattr(httpx, 'post', fake)
    result = ask(client, sample(client), 'orders', True).json()
    assert result['mode'] == mode
    assert bool(result['sources']) == bool(ids)
