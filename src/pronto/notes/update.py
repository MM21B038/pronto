"""
update_* MCP tools for notes operations.
"""

from typing import Optional
from fastmcp import FastMCP
from fastmcp.types import Textarea
from ..custom_type import NoteId, ProntoId
from .notes import NotesFile, Error

async def register_update_notes_tool(mcp: FastMCP) -> None:
    """
    Register the update notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def update_note(
        pronto_id: ProntoId,
        note_key: NoteId,
        title: Optional[str] = None,
        content: Optional[Textarea] = None,
    ):
        """
        Edit the title, content, or both for the workspace note identified by note_key. Returns the
        saved note and updates the search index.
        """
        async with NotesFile.locked(pronto_id) as notes:
            if isinstance(notes, Error):
                return notes

            note_index = await notes.find_note_index(note_key=note_key)
            if isinstance(note_index, Error):
                return note_index

            notes.notes[note_index].title = title if title is not None else notes.notes[note_index].title
            notes.notes[note_index].content = content if content is not None else notes.notes[note_index].content
            saved = await notes.save()
            if isinstance(saved, Error):
                return saved

            return {
                "status": "success",
                "message": "note updated successfully",
                "note": notes.notes[note_index],
            }
