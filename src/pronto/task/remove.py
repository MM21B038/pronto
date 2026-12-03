"""
remove_* MCP tools for task operations.
"""

from typing import List, Union
from fastmcp import FastMCP
from .task import Task

async def register_remove_task_tool(mcp: FastMCP) -> None:
    """
    Register the remove task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def remove_todo(
        proto_id: str,
        todo_key: Union[str, List[str]],
    ):
        """
        Remove task todo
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
                task.task.todo.remove(todo_item)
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
            "message": "Task todo removed successfully",
            "todo": task.task.todo
        }

    @mcp.tool()
    async def remove_report(
        proto_id: str,
    ):
        """
        Remove task report, including all sections and subsections
        """
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        await task.load()
        task.task.report = None
        await task.save()

        return {
            "status": "success",
            "message": "Task report removed successfully",
            "report": task.task.report
        }

    @mcp.tool()
    async def remove_section(
        proto_id: str,
        section_key: Union[str, List[str]],
    ):
        """
        Remove particular task report sections
        """
        wrong_keys = []
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        await task.load()
        if task.task.report is None:
            return f"Task with ID {proto_id} does not have a report."
        if len(task.task.report.sections) == 0:
            return f"Task report with ID {proto_id} does not have any sections."
        section_index = -1
        if isinstance(section_key, str):
            section_key = [section_key]
        for key in section_key:
            section_index = next((i for i, s in enumerate(task.task.report.sections) if s.section_key == key), -1)
            if section_index != -1:
                task.task.report.sections.pop(section_index)
            else:
                wrong_keys.append(key)
        await task.save()

        if wrong_keys:
            return {
                "status": "partial_success",
                "message": f"Some section keys were not found: {', '.join(wrong_keys)}",
                "report": task.task.report
            }
        return {
            "status": "success",
            "message": "Task sections removed successfully",
            "report": task.task.report
        }

    @mcp.tool()
    async def remove_subsection(
        proto_id: str,
        section_key: str,
        subsection_key: Union[str, List[str]],
    ):
        """
        Remove task report subsection in the given section
        """
        wrong_keys = []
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

        if len(task.task.report.sections[section_index].subsections) == 0 :
            return f"Section with key '{section_key}' does not have any subsections."

        if isinstance(subsection_key, str):
            subsection_key = [subsection_key]
        for key in subsection_key:
            subsection_index = next((i for i, ss in enumerate(task.task.report.sections[section_index].subsections) if ss.subsection_key == key), -1)
            if subsection_index != -1:
                task.task.report.sections[section_index].subsections.pop(subsection_index)
            else:
                wrong_keys.append(key)
        await task.save()

        if wrong_keys:
            return {
                "status": "partial_success",
                "message": f"Some subsection keys were not found: {', '.join(wrong_keys)}",
                "section": task.task.report.sections[section_index]
            }
        return {
            "status": "success",
            "message": "Task subsections removed successfully",
            "section": task.task.report.sections[section_index]
        }
