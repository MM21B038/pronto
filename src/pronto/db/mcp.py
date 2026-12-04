"""
DB MCP
"""

from fastmcp import FastMCP
from .create import register_create_db_tool
from .add import register_add_db_tool

async def db_mcp(mcp: FastMCP):
    """
    register all db mcp tools
    """
    await register_create_db_tool(mcp)
    await register_add_db_tool(mcp)
