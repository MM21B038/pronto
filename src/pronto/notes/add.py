"""
add_* MCP tools for notes operations.
"""

from typing import List, Union
from fastmcp import FastMCP
from ..custom_type import ProntoId
from .notes import NotesFile, Note, Error

async def register_add_notes_tool(mcp: FastMCP) -> None:
    """
    Register the add notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def add_note(
        pronto_id: ProntoId,
        note: Union[Note, List[Note]],
    ):
        """
        Append one note or a list of notes to the workspace. Supply a title and content for each.
        Returns notes_added with a note_key for each saved note, ready for retrieval, editing, or
        deletion.
        """
        async with NotesFile.locked(pronto_id) as notes:
            if isinstance(notes, Error):
                return notes

            if isinstance(note, Note):
                note = [note]
            notes.notes.extend(note)
            saved = await notes.save()
            if isinstance(saved, Error):
                return saved

            return {
                "status": "success",
                "message": "all provided note was successfully added in notes",
                "notes_added": note,
            }
