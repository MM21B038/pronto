"""
update_* MCP tools for task operations.
"""

from typing import List, Optional, Union
from fastmcp import FastMCP
from fastmcp.types import Textarea
from ..custom_type import ProntoId, SectionId, SubSectionId, TaskId, TodoId
from .task import TaskFile, Error, TodoStatus

async def register_update_task_tool(mcp: FastMCP) -> None:
    """
    Register the update task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def update_task_todo_status(
        pronto_id: ProntoId,
        task_id: TaskId,
        todo_key: Union[TodoId, List[TodoId]],
        status: TodoStatus,
    ):
        """
        Set the same status on one todo or a list of todo keys. Returns the full todo list. If any
        key is missing, matching items are saved and the response reports partial_success with the
        missing keys in message.
        """
        wrong_keys = []
        task = await TaskFile.from_config(pronto_id=pronto_id, task_id=task_id)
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
    async def update_task_report(
        pronto_id: ProntoId,
        task_id: TaskId,
        title: Optional[str] = None,
        description: Optional[str] = None,
        conclusion: Optional[str] = None,
    ):
        """
        Edit the task report's title, description, or conclusion. Supply the fields to change.
        Returns the full report, including its sections.
        """
        task = await TaskFile.from_config(pronto_id=pronto_id, task_id=task_id)
        if isinstance(task, Error):
            return task

        task.report.title = title if title is not None else task.report.title
        task.report.description = description if description is not None else task.report.description
        task.report.conclusion = conclusion if conclusion is not None else task.report.conclusion
        await task.save()

        return {
            "status": "success",
            "message": "Task report updated successfully",
            "report": task.report
        }

    @mcp.tool()
    async def update_task_report_section(
        pronto_id: ProntoId,
        task_id: TaskId,
        section_key: SectionId,
        title: Optional[str] = None,
        content: Optional[Textarea] = None,
    ):
        """
        Edit a report section's title, content, or both by section_key. Returns the full report
        containing the updated section.
        """
        task = await TaskFile.from_config(pronto_id=pronto_id, task_id=task_id)
        if isinstance(task, Error):
            return task

        section_index = await task.report.find_section_index(section_key=section_key)
        if isinstance(section_index, Error):
            return section_index
        
        task.report.sections[section_index].title = title if title is not None else task.report.sections[section_index].title
        task.report.sections[section_index].content = content if content is not None else task.report.sections[section_index].content
        await task.save()

        return {
            "status": "success",
            "message": "Task section updated successfully",
            "report": task.report
        }

    @mcp.tool()
    async def update_task_report_section_subsection(
        pronto_id: ProntoId,
        task_id: TaskId,
        section_key: SectionId,
        subsection_key: SubSectionId,
        title: Optional[str] = None,
        content: Optional[Textarea] = None,
    ):
        """
        Edit a subsection's title, content, or both. Identify it by its parent section_key and its
        own subsection_key. Returns the updated parent section.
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

        task.report.sections[section_index].subsections[subsection_index].title = title if title is not None else task.report.sections[section_index].subsections[subsection_index].title
        task.report.sections[section_index].subsections[subsection_index].content = content if content is not None else task.report.sections[section_index].subsections[subsection_index].content
        await task.save()

        return {
            "status": "success",
            "message": "Task subsection updated successfully",
            "section": task.report.sections[section_index]
        }
