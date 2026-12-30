"""
get_* MCP tools for notes operations.
"""

from fastmcp import FastMCP
from ..custom_type import NoteId, ProntoId
from .notes import NotesFile, Error

async def register_get_notes_tool(mcp: FastMCP) -> None:
    """
    Register the get notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def get_note(
        pronto_id: ProntoId,
        note_key: NoteId,
    ):
        """
        Read a workspace note by note_key. Use a key returned by add_note or list_or_search_notes.
        The note field contains its key, title, and content.
        """
        async with NotesFile.locked(pronto_id) as notes:
            if isinstance(notes, Error):
                return notes

            note_index = await notes.find_note_index(note_key=note_key)
            if isinstance(note_index, Error):
                return note_index

            return {
                "status": "success",
                "note": notes.notes[note_index],
            }
