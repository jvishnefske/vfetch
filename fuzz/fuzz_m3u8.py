"""Fuzz app.main._rewrite_m3u8: the HLS manifest rewrite applied to untrusted
upstream playlists in /api/proxy.

Oracles:
* never raises (any exception would be a 500 from the proxy);
* every bare URI line in the output is routed through /api/proxy;
* every URI="..." attribute in a tag line points at /api/proxy (or is empty).
"""
import re
import sys

import atheris

import _common

_common.setup_environment()

with atheris.instrument_imports(include=["app"]):
    from app.main import _rewrite_m3u8

_PROXY = "/api/proxy?url="
_ATTR = re.compile(r'URI="([^"]*)"')
_BASES = (
    "https://cdn.example.com/hls/master.m3u8",
    "http://example.org/a/b/c.m3u8?token=1",
    "https://[2001:db8::1]:8443/x/index.m3u8",
)


def TestOneInput(data: bytes) -> None:
    # Byte 0 picks the base URL; the rest is the playlist (UTF-8, lossy) so
    # plain-text seeds mutate well. A first line starting "BASE " overrides it.
    if not data:
        return
    base = _BASES[data[0] % len(_BASES)]
    body = data[1:].decode("utf-8", "replace")
    if body.startswith("BASE "):
        first, _, body = body.partition("\n")
        base = "https://" + first[5:]
    out = _rewrite_m3u8(body, base)
    for line in out.split("\n"):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            if 'URI="' in stripped:
                for value in _ATTR.findall(stripped):
                    if value and not value.startswith(_PROXY):
                        raise AssertionError(f"unproxied attribute: {line!r}")
            continue
        if not stripped.startswith(_PROXY):
            raise AssertionError(f"unproxied URI line: {line!r}")


def main() -> None:
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
