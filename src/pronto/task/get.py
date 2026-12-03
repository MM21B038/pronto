"""
get_* MCP tools for task operations.
"""

from fastmcp import FastMCP
from .task import Task

async def register_get_task_tool(mcp: FastMCP) -> None:
    """
    Register the get task tool with the FastMCP instance.
    """

    @mcp.tool()
    async def get_task_plan(
        proto_id: str,
    ):
        """
        read task plan
        """
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        await task.load()

        return {
            "plan": task.task.plan,
        }

    @mcp.tool()
    async def get_task_todo(
        proto_id: str,
    ):
        """
        get list of task todo with status
        """
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        await task.load()
        return {
            "todo": task.task.todo
        }

    @mcp.tool()
    async def get_task_report(
        proto_id: str,
    ):
        """
        get full task report
        """
        task = Task(proto_id)
        if not task.exists():
            return f"Task with ID {proto_id} does not exist."

        await task.load()

        return {
            "report": task.task.report
        }

    @mcp.tool()
    async def get_task_report_section(
        proto_id: str,
        section_key: str,
    ):
        """
        get particular task report section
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

        return {
            "section": task.task.report.sections[section_index]
        }

    @mcp.tool()
    async def get_task_report_section_subsection(
        proto_id: str,
        section_key: str,
        subsection_key: str,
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

        if task.task.report.sections[section_index].subsections is None:
            return f"Section with key '{section_key}' does not have any subsections."

        subsection_index = -1
        for i, ss in enumerate(task.task.report.sections[section_index].subsections):
            if ss.subsection_key == subsection_key:
                subsection_index = i
                break

        if subsection_index == -1 or subsection_index >= len(task.task.report.sections[section_index].subsections):
            return f"Subsection with key '{subsection_key}' not found."

        return {
            "subsection": task.task.report.sections[section_index].subsections[subsection_index]
        }


