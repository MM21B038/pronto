"""
add_* MCP tools for notes operations.
"""

from typing import List, Union
from fastmcp import FastMCP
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
        index_save = await notes.index_save()
        if isinstance(index_save, Error):
            return Error
        await notes.save()

        return {
            "status": "success",
            "message": "all provided note was successfully added in notes",
            "notes_added": note,
        }
