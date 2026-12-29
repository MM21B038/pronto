"""
init_* and unlink_* MCP tools for task operations.
"""

import secrets
import string
from contextlib import AsyncExitStack
from fastmcp import FastMCP
from .custom_type import ProntoId
from .task.task import Task, Error
from .notes.notes import NotesFile
from .db.db import DBFile

async def _generate_unique_id() -> ProntoId:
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
    async def init_pronto():
        """
        Create an empty workspace for tasks, notes, and database tables. Save the returned pronto_id
        for subsequent calls. Each call creates a separate workspace.
        """
        while True:
            pronto_id = await _generate_unique_id()
            try:
                async with AsyncExitStack() as cleanup:
                    for store in (Task, DBFile, NotesFile):
                        await store.init(pronto_id)
                        cleanup.push_async_callback(store.unlink, pronto_id)
                    cleanup.pop_all()
            except FileExistsError:
                continue
            break
        return {
            "status": "success",
            "message": "initialized the pronto successfully",
            "pronto_id": pronto_id
        }

    @mcp.tool()
    async def unlink_pronto(pronto_id: ProntoId):
        """
        Permanently delete the workspace identified by pronto_id, including its tasks, notes, search
        index, and database tables. Use this only when you intend to discard the entire workspace.
        """
        await NotesFile.unlink(pronto_id)
        await DBFile.unlink(pronto_id)
        task = await Task.unlink(pronto_id)
        if isinstance(task, Error):
            return task
        return {
            "status": "success",
            "message": "unlink the pronto successfully",
            "pronto_id": pronto_id
        }
