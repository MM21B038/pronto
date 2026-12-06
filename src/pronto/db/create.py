"""
create_* MCP tools for db operations.
"""

from fastmcp import FastMCP
from .db import DBFile, Table, Error

async def register_create_db_tool(mcp: FastMCP) -> None:
    """
    Register the create db tool with the FastMCP instance.
    """

    @mcp.tool()
    async def create_db_table(
        pronto_id: str,
        table_name: str,
    ):
        """
        create/add new table in the db
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        table = Table(
            name=table_name,
        )
        await table.add_pk_column_if_not_exist()
        db.tables.append(table)
        await db.save()

        return {
            "status": "success",
            "message": "created and added in the db successfully",
            "table": table,
            "tables_in_db": [t.name for t in db.tables]
        }
