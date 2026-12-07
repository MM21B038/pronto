"""
get_* MCP tools for notes operations.
"""

from typing import Optional
from fastmcp import FastMCP
from settings import BM25_DIR
from src.pronto.bm25_search import BM25Search, Method
from .notes import NotesFile, Error

async def register_get_notes_tool(mcp: FastMCP) -> None:
    """
    Register the get notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def get_note(
        pronto_id: str,
        note_key: Optional[str] = None,
        query: Optional[str] = None,
    ):
        """
        Returns single note or multiuple notes, having two options:
        - if using note_key returns the single exist note
        - if use query return the top 10 mathching notes
        choose only one of them
        """
        notes = await NotesFile.from_config(pronto_id)
        if isinstance(notes, Error):
            return notes

        if note_key is not None:
            note_index = await notes.find_note_index(note_key=note_key)
            if isinstance(note_index, Error):
                return note_index

            return {
                "status": "success",
                "note": notes.notes[note_index],
            }

        if query is not None:
            bm25_dir = BM25_DIR / pronto_id
            bm25_dir.mkdir(parents=True, exist_ok=True)
            bm25 = BM25Search(destination=bm25_dir)
            bm25.load()
            results = bm25.query(query=query, top_k=10)
            return {
                "status": "success",
                "note": [r.get("metadata", "text") for r in results],
            }

        return Error(message="neither note_key nor query was provided")
