"""
list_* MCP tools for notes operations.
"""

from typing import Optional
from fastmcp import FastMCP
from .notes import NotesFile, Error

async def register_list_notes_tool(mcp: FastMCP) -> None:
    """
    Register the list notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def list_note(
        pronto_id: str,
        page_no: Optional[int] = 1,
        limit: Optional[int] = 10,
        only_titles: Optional[bool] = False,
    ):
        """
        Returns the list of note using page_no to access and limit as total no of note to keep per page as a filter.
        If used only_title: true then page_no and limit will be discarded and will return all notes title with respective note_key.
        """
        notes = await NotesFile.from_config(pronto_id)
        if isinstance(notes, Error):
            return notes

        if only_titles:
            return {
                "status": "success",
                "data": [
                    {
                        "note_key": n.note_key,
                        "title": n.title,
                    }
                    for n in notes.notes
                ]
            }

        if len(notes.notes) == 0:
            return Error(
                message="Notes are empty"
            )
        
        notes_len = len(notes.notes)
        total_pages = notes_len // limit if notes_len % limit == 0 else notes_len // limit + 1
        page_no = min(page_no, total_pages)

        return {
            "status": "success",
            "notes": notes.notes[limit*(page_no-1):limit*page_no],
            "total_pages": total_pages,
            "total_notes": notes_len,
        }
