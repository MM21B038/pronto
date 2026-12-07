"""
init_* and unlink_* MCP tools for task operations.
"""

import secrets
import string
from typing import List, Optional
from fastmcp import FastMCP
from .task.task import TaskFile, Error
from .notes.notes import NotesFile
from .db.db import DBFile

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
        Initialize pronto before using other pronto tools.
        Returns the unique ID `pronto_id` with `pronto_` as prefix.
        Pronto provides task, notes and db, and all required `pronto_id` to use them:
        - `task`: platform where you can write your `plan`, `todo's` to track your job and `report` to write detailed structured report after job gets completed.
        - `notes`: platform where you can write, keep and manage note contains the information and data you would like to keep during your job.
        - `db`: platform where you can create multiple tables and can be used to keep and manage data in a structured format and even for bigger task job tracking.
        Initializing again will provide new `pronto_id` everytime, as they create a new independent system.
        You can use all initialized or provided once pronto respective `pronto_id` to the system you wanted to use.
        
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
        await DBFile.init(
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
        Deletes everything associated with the provided pronto_id.
        Cannot use the pronto_id again as the system will be deleted.
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task
        await TaskFile.unlink(pronto_id=pronto_id)
        await NotesFile.unlink(pronto_id=pronto_id)
        await DBFile.unlink(pronto_id=pronto_id)
        return {
            "status": "success",
            "message": "unlink the pronto successfully",
            "pronto_id": pronto_id
        }
