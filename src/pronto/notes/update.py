"""
update_* MCP tools for notes operations.
"""

from typing import Optional
from fastmcp import FastMCP
from fastmcp.types import Textarea
from settings import BM25_DIR
from src.pronto.bm25_search import BM25Search
from .notes import NotesFile, Error

async def register_update_notes_tool(mcp: FastMCP) -> None:
    """
    Register the update notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def update_note(
        pronto_id: str,
        note_key: str,
        title: Optional[str] = None,
        content: Optional[Textarea] = None,
    ):
        """
        Update not title or content or both
        for any of the fields, if not provided, the existing value will be kept.
        so, provide only the fields you want to update.
        """
        notes = await NotesFile.from_config(pronto_id)
        if isinstance(notes, Error):
            return notes

        note_index = await notes.find_note_index(note_key=note_key)
        if isinstance(note_index, Error):
            return note_index

        notes.notes[note_index].title = title if title is not None else notes.notes[note_index].title
        notes.notes[note_index].content = content if content is not None else notes.notes[note_index].content
        await notes.save()

        documents = [
            {
                "text": note.title + " " + note.content,
                "metadata": note.model_dump(mode="json")
            }
            for note in notes.notes
        ]

        bm25_dir = BM25_DIR / pronto_id
        bm25_dir.mkdir(parents=True, exist_ok=True)
        bm25 = BM25Search(destination=bm25_dir)
        bm25.index_save(documents)

        return {
            "status": "success",
            "message": "note updated successfully",
            "note": notes.notes[note_index],
        }
