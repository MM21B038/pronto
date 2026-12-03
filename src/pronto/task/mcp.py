"""
Task MCP
"""

from fastmcp import FastMCP
from .add import register_add_task_tool
from .get import register_get_task_tool
from .update import register_update_task_tool
from .remove import register_remove_task_tool
from .delete import register_delete_task_tool

async def task_mcp(mcp: FastMCP):
    """
    register all task mcp tools
    """
    await register_add_task_tool(mcp)
    await register_get_task_tool(mcp)
    await register_update_task_tool(mcp)
    await register_remove_task_tool(mcp)
    await register_delete_task_tool(mcp)
