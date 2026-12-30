"""
remove_* MCP tools for notes operations.
"""

from fastmcp import FastMCP
from ..custom_type import NoteId, ProntoId
from .notes import NotesFile, Error

async def register_remove_notes_tool(mcp: FastMCP) -> None:
    """
    Register the remove notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def remove_note(
        pronto_id: ProntoId,
        note_key: NoteId,
    ):
        """
        Delete the workspace note identified by note_key and update the search index. Returns the
        deleted note in the note field.
        """
        async with NotesFile.locked(pronto_id) as notes:
            if isinstance(notes, Error):
                return notes

            note_index = await notes.find_note_index(note_key=note_key)
            if isinstance(note_index, Error):
                return note_index

            note = notes.notes.pop(note_index)
            saved = await notes.save()
            if isinstance(saved, Error):
                return saved

            return {
                "status": "success",
                "message": "deleted note successfully",
                "note": note,
            }
