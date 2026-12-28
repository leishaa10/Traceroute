import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "backend"))

from app.main import app
from app.seed import seed

if os.getenv("VERCEL"):
    seed()  # load demo data each time the app starts