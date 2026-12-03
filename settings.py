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
TABLE_DIR = MEDIA_DIR / config["dirs"]["table"]

MEDIA_DIR.mkdir(parents=True, exist_ok=True)
TASK_DIR.mkdir(parents=True, exist_ok=True)
NOTES_DIR.mkdir(parents=True, exist_ok=True)
TABLE_DIR.mkdir(parents=True, exist_ok=True)

EXT = ".json"
