"""
get_* MCP tools for task operations.
"""

from fastmcp import FastMCP
from .task import TaskFile, Error

async def register_get_task_tool(mcp: FastMCP) -> None:
    """
    Register the get task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def get_task_plan(
        pronto_id: str,
    ):
        """
        Returns the plan
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        return {
            "status": "success",
            "plan": task.plan,
        }

    @mcp.tool()
    async def get_task_todo(
        pronto_id: str,
    ):
        """
        Returns the list of task todo with status
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        return {
            "status": "success",
            "todo": task.todo,
        }

    @mcp.tool()
    async def get_task_report(
        pronto_id: str,
    ):
        """
        Returns full task report
        """
        task = await TaskFile.from_config(pronto_id)
        if isinstance(task, Error):
            return task

        return {
            "status": "success",
            "report": task.report
        }

    @mcp.tool()
    async def get_task_report_section(
        pronto_id: str,
        section_key: str,
    ):
        """
        Returns particular task report section
        """
        task = await TaskFile.from_config(pronto_id)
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
        pronto_id: str,
        section_key: str,
        subsection_key: str,
    ):
        """
        Returns task report section subsection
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

        return {
            "status": "success",
            "subsection": task.report.sections[section_index].subsections[subsection_index]
        }
