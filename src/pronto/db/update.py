"""
update_* MCP tools for db operations.
"""

from typing import Any, List, Optional
from fastmcp import FastMCP
from .db import DBFile, Error, Item, DataType

async def register_update_db_tool(mcp: FastMCP) -> None:
    """
    Register the update db tool with the FastMCP instance.
    """

    @mcp.tool()
    async def update_db_table_column(
        pronto_id: str,
        table_name: str,
        column_name: str,
        update_column_name: Optional[str] = None,
        update_data_type: Optional[DataType] = None,
        update_not_null: Optional[bool] = None,
        update_unique: Optional[bool] = None,
        update_default_value: Optional[Any] = None,
        update_enum_values: Optional[List[Any]] = None,
    ):
        """
        Update db table column definition:
        - column_name
        - data_type
        - not_null
        - unique
        - default_value
        - enum_values
        for any of the fields, if not provided, the existing value will be kept.
        so, provide only the fields you want to update.
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        table = await db.get_table(table_name=table_name)
        if isinstance(table, Error):
            return table

        column = await table.find_column(column_name=column_name)
        if isinstance(column, Error):
            return column

        column.name = update_column_name if update_column_name is not None else column.name
        column.data_type = update_data_type if update_data_type is not None else column.data_type
        column.not_null = update_not_null if update_not_null is not None else column.not_null
        column.unique = update_unique if update_unique is not None else column.unique
        column.default_value = update_default_value if update_default_value is not None else column.default_value
        column.enum_values = update_enum_values if update_enum_values is not None else column.enum_values

        await db.save()

        return {
            "status": "success",
            "columns": table.columns,
        }

    @mcp.tool()
    async def update_db_table_row(
        pronto_id: str,
        table_name: str,
        primary_key_column_row_value: Any,
        items: List[Item],
    ):
        """
        Update db table row
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        table = await db.get_table(table_name=table_name)
        if isinstance(table, Error):
            return table

        primary_key_column = await table.get_primary_key_column()
        if isinstance(primary_key_column, Error):
            return primary_key_column
        primary_key_column_name = primary_key_column.name

        row_index = await table.find_row_index_with_value(column_name=primary_key_column_name, value=primary_key_column_row_value)
        if isinstance(row_index, Error):
            return row_index
        row = table.rows[row_index]

        row_dict = {}
        for item in items:
            row_dict[item.column_name] = item.value
        row_dict[primary_key_column_name] = primary_key_column_row_value
        row_dict["pk"] = row[0]
        updated_row = await db.validate_row(
            table_name=table_name,
            row=[row_dict.get(col.name) if row_dict.get(col.name) is not None else row[idx] for idx, col in enumerate(table.columns)]
        )
        if isinstance(updated_row, Error):
            return updated_row

        table.rows[row_index] = updated_row
        await db.save

        return {
            "status": "success",
            "message": "updated the row successfully",
            "row": updated_row,
        }
