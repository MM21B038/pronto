"""
delete_* MCP tools for db operations.
"""

from fastmcp import FastMCP
from ..custom_type import ProntoId
from .db import DBFile, Error

async def register_delete_db_tool(mcp: FastMCP) -> None:
    """
    Register the delete db tool with the FastMCP instance.
    """

    @mcp.tool()
    async def delete_db_table(
        pronto_id: ProntoId,
        table_name: str,
    ):
        """
        Permanently delete the named table, including its column definitions and all rows. Returns
        the remaining table names in updated_table_list_in_db.
        """
        async with DBFile.for_update(pronto_id) as db:
            if isinstance(db, Error):
                return db

            table_index = await db.get_table_index(table_name=table_name)
            if isinstance(table_index, Error):
                return table_index

            db.tables.pop(table_index)
            await db.save()

            return {
                "status": "success",
                "message": f"successfully deleted table with name:{table_name}",
                "updated_table_list_in_db": [table.name for table in db.tables],
            }
