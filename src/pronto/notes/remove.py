"""
remove_* MCP tools for notes operations.
"""

from fastmcp import FastMCP
from settings import BM25_DIR
from src.pronto.bm25_search import BM25Search
from .notes import NotesFile, Error

async def register_remove_notes_tool(mcp: FastMCP) -> None:
    """
    Register the remove notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def remove_note(
        pronto_id: str,
        note_key: str,
    ):
        """
        Remove particular note w.r.t note_key
        """
        notes = await NotesFile.from_config(pronto_id)
        if isinstance(notes, Error):
            return notes

        note_index = await notes.find_note_index(note_key=note_key)
        if isinstance(note_index, Error):
            return note_index

        note = notes.notes.pop(note_index)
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
            "message": "deleted note successfully",
            "note": note,
        }
