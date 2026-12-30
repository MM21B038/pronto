"""
get_* MCP tools for task operations.
"""

from typing import Optional
from pydantic import BaseModel, Field
from fastmcp import FastMCP
from ..custom_type import ProntoId, TaskId
from .task import Task, TaskFile, Error, TodoStatus

class Filter(BaseModel):
    status: TodoStatus

async def register_get_task_tool(mcp: FastMCP) -> None:
    """
    Register the get task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def list_tasks(pronto_id: ProntoId):
        """List the workspace's tasks by task_id, including each title and tags.
        Use a returned task_id with the same pronto_id to resume work.
        """
        return await Task.list_tasks(pronto_id)

    @mcp.tool()
    async def get_task_plan(
        pronto_id: ProntoId,
        task_id: TaskId,
    ):
        """
        Read the task's current plan. The plan field is null until a plan has been saved.
        """
        task = await TaskFile.from_config(pronto_id=pronto_id, task_id=task_id)
        if isinstance(task, Error):
            return task

        return {
            "status": "success",
            "plan": task.plan,
        }

    @mcp.tool()
    async def get_task_todo(
        pronto_id: ProntoId,
        task_id: TaskId,
        filter: Optional[Filter] = None,
    ):
        """
        List the task's todos, including each item's todo_key, value, and status. Supply
        filter.status to select one status. The todo list is empty when no items match.
        """
        task = await TaskFile.from_config(pronto_id=pronto_id, task_id=task_id)
        if isinstance(task, Error):
            return task

        return {
            "status": "success",
            "todo": task.todo if filter is None else [todo for todo in task.todo if todo.status == filter.status],
        }
