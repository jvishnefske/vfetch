"""Fuzz the recommender's query building and the URL validators.

Oracles:
* Recommender._match_query output is None or a list of OR-joined quoted
  [a-z0-9] tokens, and SQLite's FTS5 accepts it as a MATCH expression;
* Recommender.recommend() never raises on arbitrary url/title/description;
* _normalize_url is idempotent; _http_url either returns an http(s) URL or
  raises HTTPException(400).
"""
import re
import sqlite3
import sys
from urllib.parse import urlparse

import atheris

import _common

_common.setup_environment()

with atheris.instrument_imports(include=["app"]):
    from fastapi import HTTPException

    from app.main import _http_url, _normalize_url
    from app.recommender import Recommender

_SAFE = re.compile(r'"[a-z0-9]{2,}"(?: OR "[a-z0-9]{2,}")*')

REC = Recommender(":memory:")
REC.upsert("https://www.youtube.com/watch?v=1", "Rust embedded tutorial", "cargo")
REC.upsert("https://m.youtube.com/watch?v=2", "Python fuzzing", "atheris NEAR OR")


def _check_match(text: str) -> None:
    q = Recommender._match_query(text)
    if q is None:
        return
    if not _SAFE.fullmatch(q):
        raise AssertionError(f"unsafe MATCH expression: {q!r}")
    try:
        REC.conn.execute("SELECT count(*) FROM pages WHERE pages MATCH ?", (q,))
    except sqlite3.OperationalError as exc:
        raise AssertionError(f"FTS5 rejected {q!r}: {exc}") from exc


def _check_urls(url: str) -> None:
    once = _normalize_url(url)
    if _normalize_url(once) != once:
        raise AssertionError(f"_normalize_url not idempotent on {url!r}")
    try:
        checked = _http_url(url)
    except HTTPException as exc:
        if exc.status_code != 400:
            raise
        return
    if urlparse(checked).scheme not in ("http", "https"):
        raise AssertionError(f"_http_url accepted {checked!r}")


def TestOneInput(data: bytes) -> None:
    # Input is "url\ntitle\ndescription" (UTF-8, lossy); missing parts are "".
    url, _, rest = data.decode("utf-8", "replace").partition("\n")
    title, _, desc = rest.partition("\n")
    _check_match(title + " " + desc)
    _check_urls(url)
    REC.recommend(url, title, desc, n=4)


def main() -> None:
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
