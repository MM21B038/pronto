"""
Notes MCP
"""

from fastmcp import FastMCP
from .add import register_add_notes_tool
from .get import register_get_notes_tool
from .list import register_list_notes_tool
from .update import register_update_notes_tool
from .remove import register_remove_notes_tool

async def notes_mcp(mcp: FastMCP):
    """
    register all notes mcp tools
    """
    await register_add_notes_tool(mcp)
    await register_get_notes_tool(mcp)
    await register_list_notes_tool(mcp)
    await register_update_notes_tool(mcp)
    await register_remove_notes_tool(mcp)