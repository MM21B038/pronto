"""
update_* MCP tools for task operations.
"""

from typing import List, Union
from fastmcp import FastMCP
from ..custom_type import ProntoId, TaskId, TodoId
from .task import TaskFile, Error, TodoStatus

async def register_update_task_tool(mcp: FastMCP) -> None:
    """
    Register the update task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def update_task_todo_status(
        pronto_id: ProntoId,
        task_id: TaskId,
        todo_key: Union[TodoId, List[TodoId]],
        status: TodoStatus,
    ):
        """
        Set the same status on one todo or a list of todo keys. Returns the full todo list. If any
        key is missing, matching items are saved and the response reports partial_success with the
        missing keys in message.
        """
        wrong_keys = []
        async with TaskFile.for_update(pronto_id, task_id) as task:
            if isinstance(task, Error):
                return task

            if isinstance(todo_key, str):
                todo_key = [todo_key]
            for key in todo_key:
                todo_item = next((t for t in task.todo if t.todo_key == key), None)
                if todo_item:
                    todo_item.status = status
                else:
                    wrong_keys.append(key)
            await task.save()

            if wrong_keys:
                return {
                    "status": "partial_success",
                    "message": f"Some todo keys were not found: {', '.join(wrong_keys)}",
                    "todo": task.todo
                }
            return {
                "status": "success",
                "message": "Task todo status updated successfully",
                "todo": task.todo
            }
