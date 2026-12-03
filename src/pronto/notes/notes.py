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

class Error(BaseModel):
    """
    Not Exist Error
    """
    status: str = "failed"
    message: str

class Note(BaseModel):
    """
    Notes Note
    """
    model_config = ConfigDict(json_schema_extra=_hide_internal_fields)
    note_key: str = Field(default_factory=_generate_unique_id)
    title: str
    content: Textarea

class NotesFile(BaseModel):
    """
    Notes File
    """
    pronto_id: str
    title: str
    description: str
    tags: Optional[List[str]] = Field(default_factory=list, description="List of tags for the task")
    notes: List[Note] = Field(default_factory=list, description="List of note")

    @classmethod
    async def from_file(cls, pronto_id: str):
        """
        Load the task from the corresponding JSON file.
        """
        with open(NOTES_DIR / (pronto_id + EXT), "r", encoding="utf-8") as f:
            data = json.load(f)
            return NotesFile(**data)

    @classmethod
    async def init(
        cls,
        pronto_id: str,
        title: str,
        description: str,
        tags: Optional[List[str]] = None
    ):
        """
        init file
        """
        (NOTES_DIR / (pronto_id + EXT)).touch(exist_ok=True)
        post = {
            "pronto_id": pronto_id,
            "title": title,
            "description": description,
            "tags": tags or [],
            "notes": [],
        }

        (NOTES_DIR / (pronto_id + EXT)).write_text(json.dumps(post, ensure_ascii=False, indent=4), encoding="utf-8")

    @classmethod
    async def unlink(cls, pronto_id: str):
        """
        unlink task file
        """
        path = NOTES_DIR / (pronto_id + EXT)
        if path.exists():
            path.unlink()

    @classmethod
    async def from_config(cls, pronto_id):
        """
        Loading from config
        """
        if (NOTES_DIR / (pronto_id + EXT)).exists():
            with open(NOTES_DIR / (pronto_id + EXT), "r", encoding="utf-8") as f:
                data = json.load(f)
                return cls(**data)
        return Error(
            message=(
                f"`{pronto_id}` pronto_id does not exist,"
                "please recheck and provide correct id"
                "or init_pronto first If not."
            )
        )

    async def save(self):
        """
        Save the task to the corresponding JSON file.
        """
        (NOTES_DIR / (self.pronto_id + EXT)).write_text(self.model_dump_json(indent=4), encoding="utf-8")

    async def find_note_index(self, note_key: str):
        """
        find section index using section_key
        """
        for idx, note in enumerate(self.notes):
            if note.note_key == note_key:
                return idx
        return Error(
            message=(
                f"Note with note_key `{note_key}` does not exist."
                "Please recheck note_key and should be"
                "associated with correct `pronto_id`."
            )
        )
