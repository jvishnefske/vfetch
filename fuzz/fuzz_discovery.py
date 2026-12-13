"""Fuzz app.discovery.extract_links on arbitrary HTML and base URLs.

Oracles: never raises; every navigable link is an absolute http(s) URL with no
fragment; fallback entries carry url == ""; urls are unique.
"""
import sys
from urllib.parse import urlparse

import atheris

import _common

_common.setup_environment()

with atheris.instrument_imports(include=["app"]):
    from app.discovery import extract_links

_BASES = ("https://example.com/watch/", "http://[::1]:8000/p?q=1", "https://a.b/c")


def TestOneInput(data: bytes) -> None:
    # Byte 0 picks the base URL; the rest is the page (UTF-8, lossy). A first
    # line starting "BASE " supplies an arbitrary base instead.
    if not data:
        return
    base = _BASES[data[0] % len(_BASES)]
    html = data[1:].decode("utf-8", "replace")
    if html.startswith("BASE "):
        first, _, html = html.partition("\n")
        base = first[5:]
    links = extract_links(html, base)
    seen = set()
    for link in links:
        url = link["url"]
        if url == "":
            continue
        if urlparse(url).scheme not in ("http", "https"):
            raise AssertionError(f"non-http link: {url!r}")
        if "#" in url:
            raise AssertionError(f"fragment kept: {url!r}")
        if url in seen:
            raise AssertionError(f"duplicate link: {url!r}")
        seen.add(url)


def main() -> None:
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
