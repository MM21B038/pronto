"""
add_* MCP tools for task operations.
"""

from typing import List, Union
from fastmcp import FastMCP
from fastmcp.types import Textarea
from .task import Task, Todo, Report, Section, SubSection

async def register_add_task_tool(mcp: FastMCP) -> None:
    """
    Register the add task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def add_or_update_plan(
        proto_id: str,
        plan: Textarea,
    ):
        """
        Add or update task plan
        """
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        await task.load()
        old_plan, task.task.plan = task.task.plan, plan
        await task.save()
        if old_plan is None:
            return {
                "status": "success",
                "message": "Task plan added successfully",
                "plan": task.task.plan
            }
        return {
            "status": "success",
            "message": "Task plan updated successfully",
            "old_plan": old_plan,
            "plan": task.task.plan
        }

    @mcp.tool()
    async def add_todo(
        proto_id: str,
        todo: Union[str, List[str]],
    ):
        """
        Add task todo
        """
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        await task.load()
        if isinstance(todo, str):
            task.task.todo.append(Todo(content=todo))
        else:
            task.task.todo.extend([Todo(content=t) for t in todo])
        await task.save()

        return {
            "status": "success",
            "message": "Task todo added successfully",
            "todo": task.task.todo
        }

    @mcp.tool()
    async def add_report(
        proto_id: str,
        report: Report,
    ):
        """
        Add task report
        """
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        await task.load()
        task.task.report = report
        await task.save()

        return {
            "status": "success",
            "message": "Task report added successfully",
            "report": task.task.report
        }

    @mcp.tool()
    async def add_section(
        proto_id: str,
        section: Section
    ):
        """
        Add task section
        """
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        await task.load()
        if task.task.report is None:
            task.task.report = Report()
        task.task.report.append(section)
        await task.save()

        return {
            "status": "success",
            "message": "Task section added successfully",
            "report": task.task.report
        }

    @mcp.tool()
    async def add_subsection(
        proto_id: str,
        section_key: str,
        subsection: SubSection
    ):
        """
        Add task report subsection in the given section
        """
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        await task.load()
        if task.task.report is None:
            return f"Task with ID {proto_id} does not have a report."

        section_index = None
        for i, s in enumerate(task.task.report.sections):
            if s.section_key == section_key:
                section_index = i
                break

        if section_index is None or section_index >= len(task.task.report):
            return f"Section with section_key '{section_key}' not found."

        task.task.report.sections[section_index].subsections.append(subsection)
        await task.save()

        return {
            "status": "success",
            "message": "Task subsection added successfully",
            "section": task.task.report.sections[section_index]
        }
