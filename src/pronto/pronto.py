"""
init_* and unlink_* MCP tools for task operations.
"""

import secrets
import string
from typing import List, Optional
from fastmcp import FastMCP
from .task.task import TaskFile, Error
from .notes.notes import NotesFile

async def _generate_unique_id():
    """
    Generate a unique ID for a task with `pronto_` as prefix.
    """
    alphabet = string.ascii_letters + string.digits
    return f"pronto_{''.join(secrets.choice(string.digits) for _ in range(4))}_{''.join(secrets.choice(alphabet) for _ in range(6))}"

async def register_init_and_unlink_pronto_tool(mcp: FastMCP) -> None:
    """
    Register the init and unlink pronto tool with the FastMCP instance.
    """

    @mcp.tool()
    async def init_pronto(
        title: str,
        description: str,
        tags: Optional[List[str]] = None,
    ):
        """
        Initialize pronto before to get `pronto_id` to use task, notes and db.
        Returns the unique ID `pronto_id` with `pronto_` as prefix.
        Use the generated unique ID for all task, notes and db tools to use.
        Reinitializing will provide new `pronto_id`, 
        you can use all created or provided pronto `pronto_id` as a independent system.
        """
        pronto_id = await _generate_unique_id()
        await TaskFile.init(
            pronto_id=pronto_id,
            title=title,
            description=description,
            tags=tags,
        )
        await NotesFile.init(
            pronto_id=pronto_id,
            title=title,
            description=description,
            tags=tags,
        )
        return {
            "status": "success",
            "message": "initialized the pronto successfully",
            "pronto_id": pronto_id
        }

    @mcp.tool()
    async def unlink_pronto(pronto_id: str):
        """
        Unlink the pronto, deletes all data including task, notes, and db.
        deletes everything associated with the provided pronto_id.
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task
        await TaskFile.unlink(pronto_id=pronto_id)
        await NotesFile.unlink(pronto_id=pronto_id)
        return {
            "status": "success",
            "message": "unlink the pronto successfully",
            "pronto_id": pronto_id
        }
