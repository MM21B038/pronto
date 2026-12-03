"""
Notes class for operations and management
"""

import json
import secrets
import string
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field
from fastmcp.types import Textarea
from settings import NOTES_DIR, EXT

def _hide_internal_fields(schema: Dict[str, Any]) -> None:
    schema.get("properties", {}).pop("note_key", None)

def _generate_unique_id():
    """
    Generate a unique ID for a task with `pronto_` as prefix.
    """
    alphabet = string.ascii_letters + string.digits
    return f"note_{''.join(secrets.choice(alphabet) for _ in range(6))}"

class Note:
    """
    Notes Note
    """
    model_config = ConfigDict(json_schema_extra=_hide_internal_fields)
    note_key: str = Field(default_factory=lambda: _generate_unique_id)
    title: str
    content: Textarea

class NotesFile(BaseModel):
    """
    Notes File
    """
    proto_id: str
    title: str
    description: str
    tags: Optional[List[str]] = Field(default=[], description="List of tags for the task")
    notes: List[Note] = Field(default=[], description="List of note")

    @classmethod
    async def from_file(cls, proto_id: str):
        """
        Load the task from the corresponding JSON file.
        """
        with open(NOTES_DIR / (proto_id + EXT), "r", encoding="utf-8") as f:
            data = json.load(f)
            return NotesFile(**data)

    @classmethod
    async def init(
        cls,
        proto_id: str,
        title: str,
        description: str,
        tags: Optional[List[str]] = None
    ):
        """
        init file
        """
        notes_file_path = (NOTES_DIR / (proto_id + EXT)).touch(exist_ok=True)
        post = {
            "proto_id": proto_id,
            "title": title,
            "description": description,
            "tags": tags or [],
            "notes": [],
        }

        with open(notes_file_path, "w", encoding="utf-8") as f:
            json.dump(post, f, ensure_ascii=False, indent=4)

class Notes:
    """
    Task class for Pronto.
    """

    def __init__(self, proto_id: str):
        self.proto_id = proto_id
        self.notes_file_path = NOTES_DIR / (proto_id + EXT)
        self.notes: Optional[NotesFile] = None

    def exists(self) -> bool:
        """
        Check if the notes file exists.
        """
        return self.notes_file_path.exists()

    async def load(self):
        """
        Load the notes from the corresponding json file.
        """
        self.notes = await NotesFile.from_file(self.proto_id)

    async def save(self):
        """
        Save the notes to the corresponding JSON file.
        """
        if self.notes is None:
            raise ValueError("Notes is not loaded.")
        with open(self.notes_file_path, "w", encoding="utf-8") as f:
            json.dump(self.notes.model_dump(), f, ensure_ascii=False, indent=4)
