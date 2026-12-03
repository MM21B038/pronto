"""
delete_* MCP tools for task operations.
"""

from fastmcp import FastMCP
from settings import TASK_DIR, NOTES_DIR, TABLE_DIR, EXT
from .task import Task

async def register_delete_task_tool(mcp: FastMCP) -> None:
    """
    Register the delete task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def delete_task(
        proto_id: str,
    ):
        """
        Delete a task with the given proto_id, it will delete the task, notes and table.
        """
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        for directory in (TASK_DIR, NOTES_DIR, TABLE_DIR):
            path = directory / (proto_id + EXT)
            if path.exists():
                path.unlink()

        return f"Task with ID {proto_id} was deleted."
