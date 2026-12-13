"""Shared setup for the atheris harnesses."""
import os
import sys


def setup_environment() -> None:
    """Prepare the process before any app module is imported.

    app.main opens the recommender DB at import time, so point it at an
    in-memory database, and make the repo root importable from anywhere.
    """
    os.environ.setdefault("XFETCH_DB", ":memory:")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if root not in sys.path:
        sys.path.insert(0, root)
