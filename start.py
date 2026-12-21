"""Quick Demo launcher for StudyPath AI v2 (FastAPI + built React SPA)."""

import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path
import uvicorn

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
ML_DIR = ROOT_DIR / "machine-learning"
for p in (str(BACKEND_DIR), str(ML_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)


def open_browser():
    for _ in range(90):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=1) as r:
                if r.status == 200:
                    webbrowser.open("http://127.0.0.1:8000")
                    return
        except OSError:
            time.sleep(1)


if __name__ == "__main__":
    threading.Thread(target=open_browser, daemon=True).start()
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000)
