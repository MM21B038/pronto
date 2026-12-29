"""
create_* MCP tools for db operations.
"""

from fastmcp import FastMCP
from ..custom_type import ProntoId
from .db import DBFile, Table, Error

async def register_create_db_tool(mcp: FastMCP) -> None:
    """
    Register the create db tool with the FastMCP instance.
    """

    @mcp.tool()
    async def create_db_table(
        pronto_id: ProntoId,
        table_name: str,
    ):
        """
        Create an empty table with a name unique within the workspace and an automatically generated
        integer pk column. Returns the table definition and tables_in_db. Use table_name for
        subsequent column and row operations.
        """
        async with DBFile.for_update(pronto_id) as db:
            if isinstance(db, Error):
                return db

            if any(table.name == table_name for table in db.tables):
                return Error(message=f"Table {table_name} already exists")
            table = Table(
                name=table_name,
            )
            await table.add_pk_column_if_not_exist()
            db.tables.append(table)
            await db.save()

            return {
                "status": "success",
                "message": "created and added in the db successfully",
                "table": table.model_dump(exclude={"next_pk"}),
                "tables_in_db": [t.name for t in db.tables]
            }
