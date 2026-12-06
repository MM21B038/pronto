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
        Add/Replace task plan.
        Write a full plan, logic, scenario, conditions, for the job you have to do to get clear cut idea.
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
    async def add_or_replace_task_todo(
        pronto_id: str,
        todo: List[Todo],
    ):
        """
        Add/Replace todos.
        Where initial default status of each todo was pending, you can keep the status as you wanted.
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        task.todo = todo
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
        Add/Replace full task report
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
