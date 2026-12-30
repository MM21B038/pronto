"""
Task MCP
"""

from fastmcp import FastMCP
from .create import register_create_task_tool
from .add import register_add_task_tool
from .get import register_get_task_tool
from .update import register_update_task_tool
from .report import register_report_tools

async def task_mcp(mcp: FastMCP):
    """
    register all task mcp tools
    """
    await register_create_task_tool(mcp)
    await register_add_task_tool(mcp)
    await register_get_task_tool(mcp)
    await register_update_task_tool(mcp)
    await register_report_tools(mcp)
