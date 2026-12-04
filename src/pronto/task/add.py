"""
add_* MCP tools for task operations.
"""

from typing import List, Union
from fastmcp import FastMCP
from fastmcp.types import Textarea
from .task import TaskFile, Todo, Report, Section, SubSection, Error

async def register_add_task_tool(mcp: FastMCP) -> None:
    """
    Register the add task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def add_or_replace_task_plan(
        pronto_id: str,
        plan: Textarea,
    ):
        """
        Add task plan or replace existing plan
        """
        task = await TaskFile.from_config(pronto_id)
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
    async def add_task_todo(
        pronto_id: str,
        todo: Union[str, List[str]],
    ):
        """
        Add todos using pronto_id and todo
        where, todo could be the value of todo or list of value of todo's
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        if isinstance(todo, str):
            todo = [todo]
        task.todo.extend([Todo(value=t) for t in todo])
        await task.save()

        return {
            "status": "success",
            "message": "Task todo added successfully",
            "todo": task.todo,
        }

    @mcp.tool()
    async def add_or_replace_task_report(
        pronto_id: str,
        report: Report,
    ):
        """
        Add task report or replace existing report
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        task.report = report
        await task.save()

        return {
            "status": "success",
            "message": "Task report added successfully",
            "report": task.report
        }

    @mcp.tool()
    async def add_task_report_section(
        pronto_id: str,
        section: Section
    ):
        """
        Add task report section
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        task.report.sections.append(section)
        await task.save()

        return {
            "status": "success",
            "message": "Task section added successfully",
            "report": task.report
        }

    @mcp.tool()
    async def add_task_report_section_subsection(
        pronto_id: str,
        section_key: str,
        subsection: SubSection
    ):
        """
        Add task report subsection in the given section
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        section_index = await task.report.find_section_index(section_key=section_key)
        if isinstance(section_index, Error):
            return section_index

        task.report.sections[section_index].subsections.append(subsection)
        await task.save()

        return {
            "status": "success",
            "message": "Task subsection added successfully",
            "section": task.report.sections[section_index]
        }
