"""
add_* MCP tools for notes operations.
"""

from typing import List, Union
from fastmcp import FastMCP
from .notes import Notes, Note

async def register_add_notes_tool(mcp: FastMCP) -> None:
    """
    Register the add notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def add_note(
        proto_id: str,
        note: Union[Note, List[Note]],
    ):
        """
        Add single or multiple notes in your notes
        """
        notes = Notes(proto_id)
        if not notes.exists():
            return f"Task with ID {proto_id} does not exist."
        await notes.load()
        if isinstance(note, str):
            note = [note]
        notes.notes.notes.extend(note)
        notes.save()

        return {
            "status": "success",
            "message": "all provided note was successfully added in notes",
            "notes_added": note,
        }
