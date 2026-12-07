"""
get_* MCP tools for task operations.
"""

from typing import Optional
from pydantic import BaseModel, Field
from fastmcp import FastMCP
from .task import TaskFile, Error, TodoStatus

class Filter(BaseModel):
    status: TodoStatus

async def register_get_task_tool(mcp: FastMCP) -> None:
    """
    Register the get task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def get_task_plan(
        pronto_id: str,
    ):
        """
        Returns the plan
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        return {
            "status": "success",
            "plan": task.plan,
        }

    @mcp.tool()
    async def get_task_todo(
        pronto_id: str,
        filter: Optional[Filter] = None,
    ):
        """
        Returns the list of task todo with status or you can use optional filter to get all todo with specific status
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        return {
            "status": "success",
            "todo": task.todo if filter is None else [todo for todo in task.todo if todo.status == filter.status],
        }

    @mcp.tool()
    async def get_task_report(
        pronto_id: str,
    ):
        """
        Returns full task report
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        return {
            "status": "success",
            "report": task.report
        }

    @mcp.tool()
    async def get_task_report_section(
        pronto_id: str,
        section_key: str,
    ):
        """
        Returns particular task report section
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task
        
        section_index = await task.report.find_section_index(section_key=section_key)
        if isinstance(section_index, Error):
            return section_index

        return {
            "status": "success",
            "section": task.report.sections[section_index]
        }

    @mcp.tool()
    async def get_task_report_section_subsection(
        pronto_id: str,
        section_key: str,
        subsection_key: str,
    ):
        """
        Returns task report section subsection
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task
        
        section_index = await task.report.find_section_index(section_key=section_key)
        if isinstance(section_index, Error):
            return section_index

        subsection_index = await task.report.sections[section_index].find_subsection_index(subsection_key=subsection_key)
        if isinstance(subsection_index, Error):
            return subsection_index

        return {
            "status": "success",
            "subsection": task.report.sections[section_index].subsections[subsection_index]
        }
