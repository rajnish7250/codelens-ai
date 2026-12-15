import ast
import io
import re
import zipfile
from pathlib import PurePosixPath

import httpx

LIMIT = 8_000_000
BLOCK = {"node_modules", "venv", "__pycache__", "dist", "build", "vendor", "target"}
EXT = ".py .js .ts .tsx .jsx .md .txt .yaml .yml .toml .java .go .sql .json .css .html".split()
SECRET = re.compile(r"(?i)BEGIN .*PRIVATE KEY|(?:password|secret|api[_-]?key|token)['\"]?\s*[:=]\s*['\"][^'\"]+|(?:ghp_|gsk_|sk-|AKIA)[\w-]{12,}")


def github(url):
    match = re.fullmatch(r"https://github\.com/([\w-]+)/([\w.-]+)/?", url.strip(), re.ASCII)
    if not match or match[2] in {".", ".."}:
        raise ValueError("Use https://github.com/owner/repository")
    link = f"https://codeload.github.com/{match[1]}/{match[2].removesuffix('.git')}/zip/HEAD"
    data = bytearray()
    with httpx.stream("GET", link, timeout=20) as response:
        response.raise_for_status()
        for part in response.iter_bytes(65536):
            data.extend(part)
            if len(data) > LIMIT:
                raise ValueError("Archive exceeds 8 MB")
    return bytes(data)


def files(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        items = archive.infolist()
        if len(items) > 2000 or sum(i.file_size for i in items) > 20_000_000:
            raise ValueError("Limit is 2000 entries and 20 MB expanded")
        seen = set()
        for item in items:
            path = PurePosixPath(item.filename)
            name = path.name.lower()
            if (item.is_dir() or path.is_absolute() or item.file_size > 150000
                    or any(p.startswith(".") or p.lower() in BLOCK for p in path.parts)
                    or re.search(r"[\\:\x00-\x1f]|secret|credential|\.min\.|package-lock|\.env", str(path), re.I)
                    or (path.suffix.lower() not in EXT and name != "dockerfile")):
                continue
            if path in seen:
                raise ValueError("Duplicate file path")
            seen.add(path)
            try:
                source = archive.read(item).decode("utf-8-sig")
            except UnicodeDecodeError:
                continue
            if "\x00" not in source and not SECRET.search(source):
                yield str(path), source


def split(path, source):
    lines = source.splitlines()
    cuts = {1, len(lines) + 1}
    if path.endswith(".py"):
        try:
            for node in ast.parse(source).body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    cuts.add(min([node.lineno] + [d.lineno for d in node.decorator_list]))
                    cuts.add(node.end_lineno + 1)
        except (SyntaxError, RecursionError, ValueError):
            pass
    bounds = sorted(cuts)
    for start, stop in zip(bounds, bounds[1:]):
        for pos in range(start, stop, 35):
            end = min(pos + 34, stop - 1)
            code = "\n".join(lines[pos-1:end])
            if code.strip() and len(code) <= 4000:
                yield dict(path=path, start=pos, end=end, code=code)
