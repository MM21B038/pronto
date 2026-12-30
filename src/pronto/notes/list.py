"""
list_* MCP tools for notes operations.
"""

from typing import Optional
from fastmcp import FastMCP
from ..custom_type import ProntoId
from settings import BM25_DIR
from ..bm25_search import BM25Search
from .notes import NotesFile, Error

async def register_list_notes_tool(mcp: FastMCP) -> None:
    """
    Register the list notes tool with the FastMCP instance.
    """

    @mcp.tool()
    async def list_or_search_notes(
        pronto_id: ProntoId,
        page_no: Optional[int] = None,
        limit: Optional[int] = 10,
        only_titles: Optional[bool] = False,
        query: Optional[str] = None,
    ):
        """
        Browse workspace notes, look up their keys, or search their text.

        With only_titles=true, data contains all titles and note keys. This mode takes precedence
        over query and pagination.

        With query, notes contains up to limit positive-scoring BM25 matches ranked by relevance. An
        unmatched query or empty collection returns an empty notes list.

        Otherwise, browse by page_no (starting at 1) and limit (default 10). Returns notes,
        total_pages, and total_notes. Browsing or listing titles in an empty collection returns
        failed.
        """
        async with NotesFile.locked(pronto_id) as notes:
            if isinstance(notes, Error):
                return notes

            notes_len = len(notes.notes)
            limit = 10 if limit is None else limit
            if limit < 1 or (page_no is not None and page_no < 1):
                return Error(message="Page number and limit must be positive")

            if notes_len == 0:
                if query is not None and not only_titles:
                    return {"status": "success", "notes": []}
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
                if not bm25_dir.is_dir():
                    indexed = await notes.index_save()
                    if isinstance(indexed, Error):
                        return indexed
                    if not bm25_dir.is_dir():
                        return {"status": "success", "notes": []}
                bm25 = BM25Search(destination=bm25_dir)
                bm25.load()
                results = bm25.query(query=query, top_k=min(limit, notes_len))
                return {
                    "status": "success",
                    "notes": [hit["metadata"] for hit in results if hit["score"] > 0],
                }

            total_pages = notes_len // limit if notes_len % limit == 0 else notes_len // limit + 1
            page_no = min(page_no or 1, total_pages)

            return {
                "status": "success",
                "notes": notes.notes[limit*(page_no-1):limit*page_no],
                "total_pages": total_pages,
                "total_notes": notes_len,
            }
