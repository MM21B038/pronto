"""
create_* MCP tools for task operations.
"""

from typing import List, Optional
from fastmcp import FastMCP
from fastmcp.types import Textarea
from ..custom_type import ProntoId
from .task import Error, TaskFile

async def register_create_task_tool(mcp: FastMCP) -> None:
    """
    Register the create task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def create_new_task(
        pronto_id: ProntoId,
        title: str,
        description: Textarea,
        tags: Optional[List[str]] = None
    ):
        """
        Create a task with a title, description, and optional tags. Keep the returned task_id with
        its pronto_id to manage the task's plan, todos, and report.
        """
        task = await TaskFile.init(
            pronto_id=pronto_id,
            title=title,
            description=description,
            tags=tags,
        )

        if isinstance(task, Error):
            return task

        return {
            "task_id": task.task_id,
            "status": "success",
            "message": f"created new task with task_id: {task.task_id}"
        }
    
        
