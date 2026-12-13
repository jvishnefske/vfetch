# Fuzzing

Coverage-guided fuzzing with [atheris](https://github.com/google/atheris) (libFuzzer for Python).

| Target | Entry point | Oracles |
| --- | --- | --- |
| `m3u8` | `app.main._rewrite_m3u8` (untrusted upstream HLS playlists in `/api/proxy`) | never raises; every bare URI line and every `URI="..."` attribute is routed through `/api/proxy` |
| `discovery` | `app.discovery.extract_links` (untrusted HTML + base URL) | never raises; links are unique absolute http(s) URLs without fragments |
| `recommender` | `Recommender._match_query`, `Recommender.recommend`, `_normalize_url`, `_http_url` | MATCH expression is OR-joined quoted `[a-z0-9]` tokens and FTS5 accepts it; `recommend()` never raises; `_normalize_url` is idempotent; `_http_url` returns http(s) or raises HTTP 400 |

Input format: `m3u8`/`discovery` take one selector byte (base URL) followed by UTF-8 text; a first line
`BASE <url>` overrides the base. `recommender` takes `url\ntitle\ndescription`.

## Run locally

```sh
python -m venv .venv && .venv/bin/pip install -e . atheris==3.1.0   # Python 3.12/3.13
mkdir -p fuzz/work/m3u8
.venv/bin/python fuzz/fuzz_m3u8.py -max_total_time=60 fuzz/work/m3u8 fuzz/corpus/m3u8
```

The first directory collects new inputs (git-ignored); `fuzz/corpus/<target>/` holds the checked-in seeds.
Reproduce a crash with `.venv/bin/python fuzz/fuzz_<target>.py <crash-file>`.

## CI

`.github/workflows/fuzz.yml` runs every target for 60 s on pull requests and pushes to `main`, for 10 minutes
on the daily schedule, and for a chosen number of seconds via `workflow_dispatch`. The generated corpus is
carried between runs with `actions/cache`; crashing inputs are uploaded as artifacts.
