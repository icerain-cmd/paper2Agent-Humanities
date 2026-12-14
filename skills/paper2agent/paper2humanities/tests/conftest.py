from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


import os
import tempfile

# Tests that build the API without their own P2H_DATA_DIR would otherwise write sessions,
# uploads and registered agents into the real default store (<skill>/agent_store), which a
# user's server then shows. The whole test run uses a throwaway directory instead
# (set P2H_TEST_KEEP_DATA_DIR=1 to keep an explicitly configured P2H_DATA_DIR).
if os.environ.get("P2H_TEST_KEEP_DATA_DIR") != "1":
    os.environ["P2H_DATA_DIR"] = tempfile.mkdtemp(prefix="p2h-test-store-")
