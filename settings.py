"""
setup and configuring settings
"""

import tomllib
from pathlib import Path

with open("settings.toml", "rb") as f:
    config = tomllib.load(f)

ROOT_DIR = Path(__file__).parent
MEDIA_DIR = ROOT_DIR / config["dirs"]["media"]
TASK_DIR = MEDIA_DIR / config["dirs"]["task"]
NOTES_DIR = MEDIA_DIR / config["dirs"]["notes"]
DB_DIR = MEDIA_DIR / config["dirs"]["db"]
BM25_DIR = MEDIA_DIR / config["dirs"]["bm25"]

MEDIA_DIR.mkdir(parents=True, exist_ok=True)
TASK_DIR.mkdir(parents=True, exist_ok=True)
NOTES_DIR.mkdir(parents=True, exist_ok=True)
DB_DIR.mkdir(parents=True, exist_ok=True)
BM25_DIR.mkdir(parents=True, exist_ok=True)

EXT = ".json"
