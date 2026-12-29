"""
get_* MCP tools for task operations.
"""

from typing import Optional
from pydantic import BaseModel, Field
from fastmcp import FastMCP
from ..custom_type import ProntoId, SectionId, SubSectionId, TaskId
from .task import TaskFile, Error, TodoStatus

class Filter(BaseModel):
    status: TodoStatus

async def register_get_task_tool(mcp: FastMCP) -> None:
    """
    Register the get task tool with the FastMCP instance.
    """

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

    @mcp.tool()
    async def get_task_report(
        pronto_id: ProntoId,
        task_id: TaskId,
    ):
        """
        Read the full task report, including its sections and subsections. Use the returned
        section_key and subsection_key values to read or edit individual entries.
        """
        task = await TaskFile.from_config(pronto_id=pronto_id, task_id=task_id)
        if isinstance(task, Error):
            return task

        return {
            "status": "success",
            "report": task.report
        }

    @mcp.tool()
    async def get_task_report_section(
        pronto_id: ProntoId,
        task_id: TaskId,
        section_key: SectionId,
    ):
        """
        Read one section of the task report by section_key. Returns the section with its title,
        content, and subsections.
        """
        task = await TaskFile.from_config(pronto_id=pronto_id, task_id=task_id)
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
        pronto_id: ProntoId,
        task_id: TaskId,
        section_key: SectionId,
        subsection_key: SubSectionId,
    ):
        """
        Read one subsection from the task report. Supply the parent section_key and the
        subsection_key from that section. Returns the matching subsection.
        """
        task = await TaskFile.from_config(pronto_id=pronto_id, task_id=task_id)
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
