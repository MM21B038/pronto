"""
get_* MCP tools for notes operations.
"""

from fastmcp import FastMCP
from .notes import Notes

async def register_get_notes_tool(mcp: FastMCP) -> None:
    """
    Register the get notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def get_note(
        proto_id: str,
        note_key: str,
    ):
        """
        Add single or multiple notes in your notes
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
                note = n
                break

        if note is None:
            return f"note with {note_key} does not exist in notes"
        return {
            "status": "success",
            "note": note,
        }
