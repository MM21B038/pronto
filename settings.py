"""
setup and configuring settings
"""

import tomllib
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
config_path = Path("settings.toml")
if not config_path.is_file():
    config_path = ROOT_DIR / "settings.toml"

with config_path.open("rb") as f:
    config = tomllib.load(f)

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
