"""
add_* MCP tools for notes operations.
"""

from typing import List, Union
from fastmcp import FastMCP
from settings import BM25_DIR
from src.pronto.bm25_search import BM25Search
from .notes import NotesFile, Note, Error

async def register_add_notes_tool(mcp: FastMCP) -> None:
    """
    Register the add notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def add_note(
        pronto_id: str,
        note: Union[Note, List[Note]],
    ):
        """
        Add single or multiple notes at a time
        """
        notes = await NotesFile.from_config(pronto_id)
        if isinstance(notes, Error):
            return notes

        if isinstance(note, Note):
            note = [note]
        notes.notes.extend(note)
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
            "message": "all provided note was successfully added in notes",
            "notes_added": note,
        }
