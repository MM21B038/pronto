"""
remove_* MCP tools for task operations.
"""

from typing import List, Union
from fastmcp import FastMCP
from .task import TaskFile, Error

async def register_remove_task_tool(mcp: FastMCP) -> None:
    """
    Register the remove task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def remove_task_report_section(
        pronto_id: str,
        section_key: Union[str, List[str]],
    ):
        """
        Remove particular task report sections
        """
        wrong_keys = []
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        if isinstance(section_key, str):
            section_key = [section_key]
        for key in section_key:
            section_index = await task.report.find_section_index(section_key=key)
            if isinstance(section_index, Error):
                wrong_keys.append(key)
            else:
                task.report.sections.pop(section_index)
        await task.save()

        if wrong_keys:
            return {
                "status": "partial_success",
                "message": f"Some section keys were not found: {', '.join(wrong_keys)}",
                "report": task.report
            }
        return {
            "status": "success",
            "message": "Task sections removed successfully",
            "report": task.report
        }

    @mcp.tool()
    async def remove_task_report_section_subsection(
        pronto_id: str,
        section_key: str,
        subsection_key: Union[str, List[str]],
    ):
        """
        Remove task report subsections in the given section
        """
        wrong_keys = []
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        section_index = await task.report.find_section_index(section_key=section_key)
        if isinstance(section_index, Error):
            return section_index

        if isinstance(subsection_key, str):
            subsection_key = [subsection_key]
        for key in subsection_key:
            subsection_index = await task.report.sections[section_index].find_subsection_index(subsection_key=key)
            if isinstance(subsection_index, Error):
                wrong_keys.append(key)
            else:
                task.report.sections[section_index].subsections.pop(subsection_index)
        await task.save()

        if wrong_keys:
            return {
                "status": "partial_success",
                "message": f"Some subsection keys were not found: {', '.join(wrong_keys)}",
                "section": task.report.sections[section_index]
            }
        return {
            "status": "success",
            "message": "Task subsections removed successfully",
            "section": task.report.sections[section_index]
        }
