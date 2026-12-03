"""
init_* MCP tools for task operations.
"""

import secrets
import string
from typing import List, Optional
from fastmcp import FastMCP
from .task.task import TaskFile
from .notes.notes import NotesFile

async def _generate_unique_id():
    """
    Generate a unique ID for a task with `pronto_` as prefix.
    """
    alphabet = string.ascii_letters + string.digits
    return f"pronto_{''.join(secrets.choice(string.digits) for _ in range(4))}_{''.join(secrets.choice(alphabet) for _ in range(6))}"

async def register_init_pronto_tool(mcp: FastMCP) -> None:
    """
    Register the init pronto tool with the FastMCP instance.
    """

    @mcp.tool()
    async def init_pronto(
        title: str,
        description: str,
        tags: Optional[List[str]] = None,
    ):
        """
        Initialize pronto before to get `proto_id` and creation of task, notes and tables.
        Returns the unique ID `proto_id` with `pronto_` as prefix.
        Use the generated unique ID for all task, notes and table tools to use.
        Initializing again will provide new `proto_id`, 
        you can use all created or provided `proto_id` as a independent system.
        """
        proto_id = await _generate_unique_id()
        await TaskFile.init(
            proto_id=proto_id,
            title=title,
            description=description,
            tags=tags,
        )
        await NotesFile.init(
            proto_id=proto_id,
            title=title,
            description=description,
            tags=tags,
        )
