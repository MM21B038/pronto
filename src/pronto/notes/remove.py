"""
remove_* MCP tools for notes operations.
"""

from fastmcp import FastMCP
from .notes import Notes

async def register_remove_notes_tool(mcp: FastMCP) -> None:
    """
    Register the remove notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def remove_note(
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
        note_idx = -1
        for idx, n in enumerate(notes.notes.notes):
            if n.note_key == note_key:
                note_idx = idx
                break

        if note_idx:
            return f"Not found any note with {note_key} note_key"
        note = notes.notes.notes.pop(note_idx)
        return {
            "status": "success",
            "message": "deleted note successfully",
            "note": note,
        }
