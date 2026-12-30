"""
add_* MCP tools for task operations.
"""

from typing import List
from fastmcp import FastMCP
from fastmcp.types import Textarea
from ..custom_type import ProntoId, TaskId
from .task import TaskFile, Todo, Error

async def register_add_task_tool(mcp: FastMCP) -> None:
    """
    Register the add task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def add_or_replace_task_plan(
        pronto_id: ProntoId,
        task_id: TaskId,
        plan: Textarea,
    ):
        """
        Set the task's full plan text. Returns plan and, when replacing an existing plan, old_plan.
        """
        async with TaskFile.for_update(pronto_id, task_id) as task:
            if isinstance(task, Error):
                return task
        
            old_plan, task.plan = task.plan, plan
            await task.save()

            if old_plan is None:
                return {
                    "status": "success",
                    "message": "Task plan added successfully",
                    "plan": task.plan
                }
            return {
                "status": "success",
                "message": "Task plan updated successfully",
                "old_plan": old_plan,
                "plan": task.plan
            }

    @mcp.tool()
    async def add_or_replace_task_todo(
        pronto_id: ProntoId,
        task_id: TaskId,
        todo: List[Todo],
    ):
        """
        Replace the task's entire todo list. Supply each item's value and optionally its status,
        which defaults to pending. An empty list clears all todos. The returned todo list includes
        each todo_key for update_task_todo_status.
        """
        async with TaskFile.for_update(pronto_id, task_id) as task:
            if isinstance(task, Error):
                return task

            task.todo = todo
            await task.save()

            return {
                "status": "success",
                "message": "Task todo added successfully",
                "todo": task.todo,
            }
