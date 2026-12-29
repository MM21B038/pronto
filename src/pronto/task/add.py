"""
add_* MCP tools for task operations.
"""

from typing import List
from fastmcp import FastMCP
from fastmcp.types import Textarea
from ..custom_type import ProntoId, SectionId, TaskId
from .task import TaskFile, Todo, Report, Section, SubSection, Error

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
        task = await TaskFile.from_config(pronto_id=pronto_id, task_id=task_id)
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
        task = await TaskFile.from_config(pronto_id=pronto_id, task_id=task_id)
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
        pronto_id: ProntoId,
        task_id: TaskId,
        report: Report,
    ):
        """
        Replace the entire task report, including its sections and subsections. Returns the saved
        report with its section and subsection keys. Use update_task_report for a title,
        description, or conclusion edit.
        """
        task = await TaskFile.from_config(pronto_id=pronto_id, task_id=task_id)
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
        pronto_id: ProntoId,
        task_id: TaskId,
        section: Section
    ):
        """
        Append a section to the task report. Supply its title and content, plus any initial
        subsections. The returned report includes the new section_key for later reads and edits.
        """
        task = await TaskFile.from_config(pronto_id=pronto_id, task_id=task_id)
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
        pronto_id: ProntoId,
        task_id: TaskId,
        section_key: SectionId,
        subsection: SubSection
    ):
        """
        Append a subsection with a title and content to the section identified by section_key.
        Returns the parent section with the new subsection_key.
        """
        task = await TaskFile.from_config(pronto_id=pronto_id, task_id=task_id)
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
