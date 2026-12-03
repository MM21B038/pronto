"""
update_* MCP tools for task operations.
"""

from typing import List, Optional, Union
from fastmcp import FastMCP
from .task import Task, Section, SubSection, TodoStatus

async def register_update_task_tool(mcp: FastMCP) -> None:
    """
    Register the update task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def update_todo_status(
        proto_id: str,
        todo_key: Union[str, List[str]],
        status: TodoStatus,
    ):
        """
        Update task todo status
        """
        wrong_keys = []
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        await task.load()
        if isinstance(todo_key, str):
            todo_key = [todo_key]
        for key in todo_key:
            todo_item = next((t for t in task.task.todo if t.todo_key == key), None)
            if todo_item:
                todo_item.status = status
            else:
                wrong_keys.append(key)
        await task.save()

        if wrong_keys:
            return {
                "status": "partial_success",
                "message": f"Some todo keys were not found: {', '.join(wrong_keys)}",
                "todo": task.task.todo
            }
        return {
            "status": "success",
            "message": "Task todo status updated successfully",
            "todo": task.task.todo
        }

    @mcp.tool()
    async def update_report(
        proto_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        conclusion: Optional[str] = None,
    ):
        """
        Update task report title or description or conclusion
        for any of the fields, if not provided, the existing value will be kept.
        so, provide only the fields you want to update.
        """
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        await task.load()
        task.task.report.title = title if title is not None else task.task.report.title
        task.task.report.description = description if description is not None else task.task.report.description
        task.task.report.conclusion = conclusion if conclusion is not None else task.task.report.conclusion
        await task.save()

        return {
            "status": "success",
            "message": "Task report updated successfully",
            "report": task.task.report
        }

    @mcp.tool()
    async def update_section(
        proto_id: str,
        section_key: str,
        section: Section
    ):
        """
        update particular task report section
        """
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        await task.load()
        if task.task.report is None:
            return f"Task with ID {proto_id} does not have a report."
        if len(task.task.report.sections) == 0:
            return f"Task report with ID {proto_id} does not have any sections."
        section_index = -1
        for i, s in enumerate(task.task.report.sections):
            if s.section_key == section_key:
                section_index = i
                break
        if section_index == -1 or section_index >= len(task.task.report.sections):
            return f"Section with key '{section_key}' not found."
        task.task.report.sections[section_index] = section
        await task.save()

        return {
            "status": "success",
            "message": "Task section updated successfully",
            "report": task.task.report
        }

    @mcp.tool()
    async def update_subsection(
        proto_id: str,
        section_key: str,
        subsection_key: str,
        subsection: SubSection
    ):
        """
        Update task report subsection in the given section
        """
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        await task.load()
        if task.task.report is None:
            return f"Task with ID {proto_id} does not have a report."
        if len(task.task.report.sections) == 0:
            return f"Task report with ID {proto_id} does not have any sections."

        section_index = -1
        for i, s in enumerate(task.task.report.sections):
            if s.section_key == section_key:
                section_index = i
                break

        if section_index == -1 or section_index >= len(task.task.report.sections):
            return f"Section with key '{section_key}' not found."

        if len(task.task.report.sections[section_index].subsections) == 0:
            return f"Section with key '{section_key}' does not have any subsections."

        subsection_index = -1
        for i, ss in enumerate(task.task.report.sections[section_index].subsections):
            if ss.subsection_key == subsection_key:
                subsection_index = i
                break

        if subsection_index == -1 or subsection_index >= len(task.task.report.sections[section_index].subsections):
            return f"Subsection with key '{subsection_key}' not found."

        task.task.report.sections[section_index].subsections[subsection_index] = subsection
        await task.save()

        return {
            "status": "success",
            "message": "Task subsection updated successfully",
            "section": task.task.report.sections[section_index]
        }
