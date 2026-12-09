"""
get_* MCP tools for notes operations.
"""

from fastmcp import FastMCP
from .notes import NotesFile, Error

async def register_get_notes_tool(mcp: FastMCP) -> None:
    """
    Register the get notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def get_note(
        pronto_id: str,
        note_key: str,
    ):
        """
        Returns single note associated with the provided note_key
        """
        notes = await NotesFile.from_config(pronto_id)
        if isinstance(notes, Error):
            return notes

        note_index = await notes.find_note_index(note_key=note_key)
        if isinstance(note_index, Error):
            return note_index

        return {
            "status": "success",
            "note": notes.notes[note_index],
        }
