"""
update_* MCP tools for task operations.
"""

from typing import List, Optional, Union
from fastmcp import FastMCP
from fastmcp.types import Textarea
from .task import TaskFile, SubSection, Error, TodoStatus

async def register_update_task_tool(mcp: FastMCP) -> None:
    """
    Register the update task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def update_todo_status(
        pronto_id: str,
        todo_key: Union[str, List[str]],
        status: TodoStatus,
    ):
        """
        Update task todo status
        """
        wrong_keys = []
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        if isinstance(todo_key, str):
            todo_key = [todo_key]
        for key in todo_key:
            todo_item = next((t for t in task.todo if t.todo_key == key), None)
            if todo_item:
                todo_item.status = status
            else:
                wrong_keys.append(key)
        await task.save()

        if wrong_keys:
            return {
                "status": "partial_success",
                "message": f"Some todo keys were not found: {', '.join(wrong_keys)}",
                "todo": task.todo
            }
        return {
            "status": "success",
            "message": "Task todo status updated successfully",
            "todo": task.todo
        }

    @mcp.tool()
    async def update_report(
        pronto_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        conclusion: Optional[str] = None,
    ):
        """
        Update task report title or description or conclusion
        for any of the fields, if not provided, the existing value will be kept.
        so, provide only the fields you want to update.
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        task.report.title = title if title is not None else task.task.report.title
        task.report.description = description if description is not None else task.task.report.description
        task.report.conclusion = conclusion if conclusion is not None else task.task.report.conclusion
        await task.save()

        return {
            "status": "success",
            "message": "Task report updated successfully",
            "report": task.report
        }

    @mcp.tool()
    async def update_section(
        pronto_id: str,
        section_key: str,
        title: Optional[str] = None,
        content: Optional[Textarea] = None,
        subsections: Optional[List[SubSection]] = None,
    ):
        """
        Update task report particular section title or content or subsections
        for any of the fields, if not provided, the existing value will be kept.
        so, provide only the fields you want to update.
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        section_index = await task.report.find_section_index(section_key=section_key)
        if isinstance(section_index, Error):
            return section_index
        
        task.report.sections[section_index].title = title if title is not None else task.report.sections[section_index].title
        task.report.sections[section_index].content = content if content is not None else task.report.sections[section_index].content
        task.report.sections[section_index].subsections = subsections if subsections is not None else task.report.sections[section_index].subsections
        await task.save()

        return {
            "status": "success",
            "message": "Task section updated successfully",
            "report": task.report
        }

    @mcp.tool()
    async def update_subsection(
        pronto_id: str,
        section_key: str,
        subsection_key: str,
        title: Optional[str] = None,
        content: Optional[Textarea] = None,
    ):
        """
        Update task report section particular subsection title or content
        for any of the fields, if not provided, the existing value will be kept.
        so, provide only the fields you want to update.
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

        task.report.sections[section_index].subsections[subsection_index].title = title if title is not None else task.report.sections[section_index].subsections[subsection_index].title
        task.report.sections[section_index].subsections[subsection_index].content = content if content is not None else task.report.sections[section_index].subsections[subsection_index].content
        await task.save()

        return {
            "status": "success",
            "message": "Task subsection updated successfully",
            "section": task.report.sections[section_index]
        }
