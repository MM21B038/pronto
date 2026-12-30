"""
Notes class for operations and management
"""

import json
import re
import shutil
import secrets
import string
from contextlib import asynccontextmanager
from filelock import AsyncSoftFileLock
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator
from fastmcp.types import Textarea
from ..bm25_search import BM25Search
from ..storage import write_json
from ..custom_type import NoteId, ProntoId
from settings import NOTES_DIR, BM25_DIR, EXT


def _hide_internal_fields(schema: Dict[str, Any]) -> None:
    schema.get("properties", {}).pop("note_key", None)

def _generate_unique_id() -> NoteId:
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
    note_key: NoteId = Field(default_factory=_generate_unique_id)
    title: str
    content: Textarea

class NotesFile(BaseModel):
    """
    Notes File
    """
    model_config = ConfigDict(extra="allow")
    pronto_id: ProntoId
    notes: List[Note] = Field(default_factory=list)

    @field_validator("notes", mode="before")
    @classmethod
    def normalize_notes(cls, value):
        return [] if value is None else value

    @staticmethod
    def _workspace_lock(pronto_id: ProntoId):
        return AsyncSoftFileLock(NOTES_DIR / f"{pronto_id}.lock")

    @classmethod
    @asynccontextmanager
    async def locked(cls, pronto_id: ProntoId):
        async with cls._workspace_lock(pronto_id):
            yield await cls.from_config(pronto_id)

    @classmethod
    async def from_file(cls, pronto_id: ProntoId):
        """
        Load the task from the corresponding JSON file.
        """
        with open(NOTES_DIR / (pronto_id + EXT), "r", encoding="utf-8") as f:
            data = json.load(f)
            return NotesFile(**data)

    @classmethod
    async def init(
        cls,
        pronto_id: ProntoId,
    ):
        """
        init file
        """
        async with cls._workspace_lock(pronto_id):
            path = NOTES_DIR / (pronto_id + EXT)
            write_json(path, cls(pronto_id=pronto_id).model_dump_json(indent=4), create=True)

    @classmethod
    async def unlink(cls, pronto_id: ProntoId):
        """
        unlink task file
        """
        async with cls._workspace_lock(pronto_id):
            path = NOTES_DIR / (pronto_id + EXT)
            if path.exists():
                path.unlink()
            index = BM25_DIR / pronto_id
            if index.is_dir():
                shutil.rmtree(index)

    @classmethod
    async def from_config(cls, pronto_id: ProntoId):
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
        indexed = await self.index_save()
        if isinstance(indexed, Error):
            return indexed
        try:
            write_json(NOTES_DIR / (self.pronto_id + EXT), self.model_dump_json(indent=4))
        except OSError:
            # A later search can rebuild from the last committed notes file.
            self.clear_index()
            raise

    def clear_index(self):
        path = BM25_DIR / self.pronto_id
        if path.is_dir():
            shutil.rmtree(path)

    async def find_note_index(self, note_key: NoteId):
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

    async def index_save(self):
        """
        index notes and save at the destination
        """
        try:
            if not any(re.search(r"\w", note.title + note.content) for note in self.notes):
                self.clear_index()
                return True

            documents = [
                {
                    "text": note.title + " " + note.content,
                    "metadata": note.model_dump(mode="json")
                }
                for note in self.notes
            ]

            bm25_dir = BM25_DIR / self.pronto_id
            bm25_dir.mkdir(parents=True, exist_ok=True)
            bm25 = BM25Search(destination=bm25_dir)
            bm25.index_save(documents)
            return True
        except Exception as e:
            self.clear_index()
            return Error(message=str(e))
