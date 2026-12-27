"""Point the recommender at a throwaway DB before app.main is imported."""
import atexit
import os
import shutil
import tempfile

# A private (0700) directory from mkdtemp, not a guessable name from the
# deprecated tempfile.mktemp, which another process could claim first.
_DB_DIR = tempfile.mkdtemp(prefix="xfetch-test-")
atexit.register(shutil.rmtree, _DB_DIR, ignore_errors=True)
os.environ.setdefault("XFETCH_DB", os.path.join(_DB_DIR, "xfetch-test.db"))
