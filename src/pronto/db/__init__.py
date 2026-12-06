"""
DB MCP
"""

from fastmcp import FastMCP
from .create import register_create_db_tool
from .add import register_add_db_tool
from .update import register_update_db_tool
from .get import register_get_db_tool
from .remove import register_remove_db_tool
from .delete import register_delete_db_tool

async def db_mcp(mcp: FastMCP):
    """
    register all db mcp tools
    """
    await register_create_db_tool(mcp)
    await register_add_db_tool(mcp)
    await register_update_db_tool(mcp)
    await register_get_db_tool(mcp)
    await register_remove_db_tool(mcp)
    await register_delete_db_tool(mcp)
