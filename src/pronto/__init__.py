"""
main runner
"""

import asyncio
from fastmcp import FastMCP
from .pronto import register_init_and_unlink_pronto_tool
from .task import task_mcp
from .notes import notes_mcp
from .db import db_mcp


async def _run() -> None:
    """
    Async server setup and runner
    """
    mcp = FastMCP("pronto")
    await register_init_and_unlink_pronto_tool(mcp)
    await task_mcp(mcp)
    await notes_mcp(mcp)
    await db_mcp(mcp)
    await mcp.run_async(transport="http", host="0.0.0.0", port=2343)


def main() -> None:
    """
    Synchronous entry point for [project.scripts]
    """
    asyncio.run(_run())


if __name__ == "__main__":
    main()
