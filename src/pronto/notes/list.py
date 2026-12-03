"""
list_* MCP tools for notes operations.
"""

from typing import List, Union
from pydantic import BaseModel, Field
from fastmcp import FastMCP
from .notes import NotesFile, Error, Note

class SearchFilter(BaseModel):
    """
    Search filter with match similar note title
    """
    query: str = Field(..., description="find and list all the note simantic with the note title")

class LastN(BaseModel):
    """
    list last n
    """
    limit: int = Field(default=5, le=10, description="max no of note")

    async def apply(self, notes: List[Note]):
        """
        Apply filter
        """
        total = len(notes)
        if self.limit < total:
            return notes[-1*self.limit:], total
        return notes, total


class PaginationFilter(BaseModel):
    """
    Pagination based filter
    """
    page_no: int = Field(default=1, ge=1, description="page no")
    limit: int = Field(default=5, le=10, description="max no of note in page")
    tail: bool = Field(default=True, description="from head or tail, default was from tail")

    async def apply(self, notes: List[Note]):
        """
        Apply filter
        """
        total = len(notes)
        v = -1 if self.tail else 1
        if self.page_no*self.limit <= total:
            return notes[v*self.limit*(self.page_no-(1*v)):v*self.limit*self.page_no], total
        if self.tail:
            return notes[v*self.limit:], total
        return notes[:v*self.limit], total


async def register_list_notes_tool(mcp: FastMCP) -> None:
    """
    Register the list notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def list_notes(
        pronto_id: str,
        option: Union[PaginationFilter, LastN] = Field(..., description="Choose Filter")
    ):
        """
        Add single or multiple notes in your notes
        """
        notes = await NotesFile.from_config(pronto_id)
        if isinstance(notes, Error):
            return notes

        if len(notes.notes) == 0:
            return Error(
                message="Notes are empty"
            )
        
        note, total = await option.apply(notes.notes)
        return {
            "status": "success",
            "notes": note,
            "total_notes": total,
        }

    @mcp.tool()
    async def list_notes_title(
        pronto_id: str
    ):
        """
        list only note_key and title
        """
        notes = await NotesFile.from_config(pronto_id)
        if isinstance(notes, Error):
            return notes
        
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
