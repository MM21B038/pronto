"""
add_* MCP tools for db operations.
"""

from typing import Any, List, Optional
from fastmcp import FastMCP
from .db import DBFile, Column, Item, Error

async def register_add_db_tool(mcp: FastMCP) -> None:
    """
    Register the add db tool with the FastMCP instance.
    """

    @mcp.tool()
    async def add_db_table_column(
        pronto_id: str,
        table_name: str,
        column: Column,
        exist_row_value: Optional[Any]=None,
    ):
        """
        add new column in the table
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        table = await db.add_column(table_name=table_name, column=column, exist_row_value=exist_row_value)
        if isinstance(table, Error):
            return table

        await db.save()

        return {
            "status": "success",
            "message": "added new column successfully",
            "columns": table.columns
        }

    # @mcp.tool()
    # async def add_db_table_secondary_key(
    #     pronto_id: str,
    #     table_name: str,
    #     column: SecondaryKey,
    #     exist_row_value: Optional[Any]=None,
    # ):
    #     """
    #     add new column in the table type secondary key type column
    #     """
    #     db = await DBFile.from_config(pronto_id)
    #     if isinstance(db, Error):
    #         return db

    #     table = await db.add_column(table_name=table_name, column=column, exist_row_value=exist_row_value)
    #     if isinstance(table, Error):
    #         return table

    #     await db.save()

    #     return {
    #         "status": "success",
    #         "message": "added new column successfully",
    #         "columns": table.columns
    #     }

    @mcp.tool()
    async def add_db_table_row(
        pronto_id: str,
        table_name: str,
        items: List[Item],
    ):
        """
        add new row in the table
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        row = await db.add_row(table_name=table_name, items=items)
        if isinstance(row, Error):
            return row

        await db.save()

        return {
            "status": "success",
            "message": "added new row successfully",
            "row": row
        }
