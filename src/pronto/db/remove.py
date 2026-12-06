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
        remove/deletes the particular column of the stable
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
        primary_key_value: Any,
    ):
        """
        remove particular row of the table with same primary_key column with provided value
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        table = await db.get_table(table_name=table_name)
        if isinstance(table, Error):
            return table

        primary_key_column = await table.get_primary_key_column()
        row_index_with_value = await table.find_row_index_with_value(column_name=primary_key_column.name, value=primary_key_value)
        if isinstance(row_index_with_value, Error):
            return row_index_with_value
        
        table.rows.pop(row_index_with_value)
        await db.save()

        return {
            "status": "success",
            "message": f"successfully removed row from table with primary_key column data with value:{primary_key_value}",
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
        remove particular row of the table with matching either first or all row column value with the provided value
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
