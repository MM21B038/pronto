"""
add_* MCP tools for db operations.
"""

from typing import Any, List, Optional
from fastmcp import FastMCP
from ..custom_type import ProntoId
from .db import DBFile, Column, Item, Error

async def register_add_db_tool(mcp: FastMCP) -> None:
    """
    Register the add db tool with the FastMCP instance.
    """

    @mcp.tool()
    async def add_db_table_column(
        pronto_id: ProntoId,
        table_name: str,
        column: Column,
        exist_row_value: Optional[Any]=None,
    ):
        """
        Append a column definition to a named table. Supply its name and data_type, plus enum_values
        for an enum. Existing rows receive exist_row_value or the column default. The values must
        satisfy the column constraints. Returns the updated columns.
        """
        async with DBFile.for_update(pronto_id) as db:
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

    @mcp.tool()
    async def add_db_table_row(
        pronto_id: ProntoId,
        table_name: str,
        items: List[Item],
    ):
        """
        Insert one row using items containing column_name and value. Omitted columns use their
        defaults. The table assigns the integer pk. Returns row as an array in column order, with pk
        first.
        """
        async with DBFile.for_update(pronto_id) as db:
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
