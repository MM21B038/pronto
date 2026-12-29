"""
remove_* MCP tools for db operations.
"""

from typing import Any, Optional
from fastmcp import FastMCP
from ..custom_type import ProntoId
from .db import DBFile, Error, values_equal

async def register_remove_db_tool(mcp: FastMCP) -> None:
    """
    Register the remove db tool with the FastMCP instance.
    """

    @mcp.tool()
    async def remove_db_table_column(
        pronto_id: ProntoId,
        table_name: str,
        column_name: str,
    ):
        """
        Delete a named column and its values from every row in the table. Primary key columns are
        protected. Returns the remaining columns in updated_column_list_in_table.
        """
        async with DBFile.for_update(pronto_id) as db:
            if isinstance(db, Error):
                return db

            table = await db.get_table(table_name=table_name)
            if isinstance(table, Error):
                return table

            column_index = await table.find_column_index(column_name=column_name)
            if isinstance(column_index, Error):
                return column_index

            if column_name in ("pk", table.primary_key):
                return Error(message="Cannot remove a primary key column")
            table.columns.pop(column_index)
            for row in table.rows:
                row.pop(column_index)
            await db.save()

            return {
                "status": "success",
                "message": f"successfully removed table column with name:{column_name}",
                "updated_column_list_in_table": table.columns
            }

    @mcp.tool()
    async def remove_db_table_row(
        pronto_id: ProntoId,
        table_name: str,
        column_name: str,
        value: Any,
        all: Optional[bool] = False,
    ):
        """
        Delete the first row whose cell in column_name matches value in both type and value. Set
        all=true to delete every match. Use column_name="pk" to target a generated row key. Returns
        failed if no row matches.
        """
        async with DBFile.for_update(pronto_id) as db:
            if isinstance(db, Error):
                return db

            table = await db.get_table(table_name=table_name)
            if isinstance(table, Error):
                return table

            row_index = await table.find_row_index_with_value(column_name=column_name, value=value)
            if isinstance(row_index, Error):
                return row_index

            if not all:
                table.rows.pop(row_index)
                await db.save()

                return {
                    "status": "success",
                    "message": f"successfully removed the single row from table with value:{value} in column:{column_name}",
                }

            column_index = await table.find_column_index(column_name)
            previous_count = len(table.rows)
            table.rows = [row for row in table.rows if not values_equal(row[column_index], value)]
            removed_count = previous_count - len(table.rows)
            await db.save()

            return {
                "status": "success",
                "message": f"successfully removed all row from table with value:{value} in column:{column_name}, total rows removed:{removed_count}",
            }
