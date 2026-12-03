"""
update_* MCP tools for notes operations.
"""

from typing import Optional
from fastmcp import FastMCP
from fastmcp.types import Textarea
from .notes import Notes

async def register_update_notes_tool(mcp: FastMCP) -> None:
    """
    Register the update notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def update_note(
        proto_id: str,
        note_key: str,
        title: Optional[str] = None,
        content: Optional[Textarea] = None,
    ):
        """
        Update not title or content or both
        for any of the fields, if not provided, the existing value will be kept.
        so, provide only the fields you want to update.
        """
        notes = Notes(proto_id)
        if not notes.exists():
            return f"Task with ID {proto_id} does not exist."
        await notes.load()
        if len(notes.notes.notes) == 0:
            return "Notes are empty"
        note = None
        for n in notes.notes.notes:
            if n.note_key == note_key:
                n.title = title if title is not None else n.title
                n.content = content if content is not None else n.content
                note = n
                break

        if note is None:
            return f"note with {note_key} does not exist in notes"
        return {
            "status": "success",
            "message": "note updated successfully",
            "note": note,
        }
