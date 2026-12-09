"""
list_* MCP tools for notes operations.
"""

from typing import Optional
from fastmcp import FastMCP
from settings import BM25_DIR
from src.pronto.bm25_search import BM25Search
from .notes import NotesFile, Error

async def register_list_notes_tool(mcp: FastMCP) -> None:
    """
    Register the list notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def list_or_search_notes(
        pronto_id: str,
        page_no: Optional[int] = None,
        limit: Optional[int] = 10,
        only_titles: Optional[bool] = False,
        query: Optional[str] = None,
    ):
        """
        Returns the list of notes.
        There are three options:
        1. page_no and limit: returns all notes in that page_no and as per the limit of no of note per page.
        2. only_title: returns all notes title and associated note_key in the notes.
        3. query and limit: returns top n (limit) notes relevant to the query using BM25 as a backend for lexical similarity.
        """
        notes = await NotesFile.from_config(pronto_id)
        if isinstance(notes, Error):
            return notes

        notes_len = len(notes.notes)
        if len(notes_len) == 0:
            return Error(message="Notes is empty")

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

        if query is not None:
            bm25_dir = BM25_DIR / pronto_id
            bm25_dir.mkdir(parents=True, exist_ok=True)
            bm25 = BM25Search(destination=bm25_dir)
            bm25.load()
            results = bm25.query(query=query, top_k=min(limit, notes_len))
            return {
                "status": "success",
                "notes": [r.get("metadata", "text") for r in results],
            }

        total_pages = notes_len // limit if notes_len % limit == 0 else notes_len // limit + 1
        page_no = min(page_no, total_pages)

        return {
            "status": "success",
            "notes": notes.notes[limit*(page_no-1):limit*page_no],
            "total_pages": total_pages,
            "total_notes": notes_len,
        }
