"""
remove_* MCP tools for db operations.
"""

from typing import Any, Optional
from fastmcp import FastMCP
from .db import DBFile, Error

async def register_remove_db_tool(mcp: FastMCP) -> None:
    """
    Register the remove db tool with the FastMCP instance.
    """

    @mcp.tool()
    async def remove_db_table_column(
        pronto_id: str,
        table_name: str,
        column_name: str,
    ):
        """
        Remove the particular column of the table
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        table = await db.get_table(table_name=table_name)
        if isinstance(table, Error):
            return table

        column_index = await table.find_column_index(column_name=column_name)
        if isinstance(column_index, Error):
            return column_index

        table.columns.pop(column_index)
        for row in table.rows:
            row.item.pop(column_index)
        await db.save()

        return {
            "status": "success",
            "message": f"successfully removed table column with name:{column_name}",
            "updated_column_list_in_table": table.columns
        }

    @mcp.tool()
    async def remove_db_table_row(
        pronto_id: str,
        table_name: str,
        column_name: str,
        value: Any,
        all: Optional[bool] = False,
    ):
        """
        Remove particular row of the table matching column value either only first finding or all rows
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        table = await db.get_table(table_name=table_name)
        if isinstance(table, Error):
            return table

        column_index = await table.find_column_index(column_name=column_name)
        if isinstance(column_index, Error):
            return column_index

        if not all:
            row_index = await table.find_row_index_with_value(column_name=column_name, value=value)
            if isinstance(row_index, Error):
                return row_index

            table.rows.pop(row_index)
            await db.save()

            return {
                "status": "success",
                "message": f"successfully removed the single row from table with value:{value} in column:{column_name}",
            }
        
        total_pop = []
        for idx, row in enumerate(table.rows):
            if row.item[column_index] == value:
                total_pop.append(idx)

        if not total_pop:
            return Error(
                message=f"no matching row found with value:{value} in column:{column_name} in table:{table_name}"
            )

        for pop in total_pop:
            table.rows.pop(pop)
        await db.save()

        return {
            "status": "success",
            "message": f"successfully removed all row from table with value:{value} in column:{column_name}, total rows removed:{len(total_pop)}",
        }
