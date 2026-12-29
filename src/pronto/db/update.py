"""
update_* MCP tools for db operations.
"""

from typing import Any, List, Optional
from fastmcp import FastMCP
from ..custom_type import ProntoId
from .db import DBFile, Error, Item, DataType

async def register_update_db_tool(mcp: FastMCP) -> None:
    """
    Register the update db tool with the FastMCP instance.
    """

    @mcp.tool()
    async def update_db_table_column(
        pronto_id: ProntoId,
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
        Change a column's name, type, constraints, default, or enum choices. Identify it by its
        current column_name and supply the update fields to apply. The generated pk is protected.
        The new definition and existing rows must validate before saving. Returns the updated
        columns.
        """
        async with DBFile.for_update(pronto_id) as db:
            if isinstance(db, Error):
                return db

            table = await db.get_table(table_name=table_name)
            if isinstance(table, Error):
                return table

            column = await table.find_column(column_name=column_name)
            if isinstance(column, Error):
                return column

            if column_name == "pk":
                return Error(message="Cannot change the generated pk column")
            if update_column_name is not None and update_column_name != column_name and any(
                other.name == update_column_name for other in table.columns
            ):
                return Error(message=f"Column {update_column_name} already exists")

            column.name = update_column_name if update_column_name is not None else column.name
            column.data_type = update_data_type if update_data_type is not None else column.data_type
            column.not_null = update_not_null if update_not_null is not None else column.not_null
            column.unique = update_unique if update_unique is not None else column.unique
            column.default_value = update_default_value if update_default_value is not None else column.default_value
            column.enum_values = update_enum_values if update_enum_values is not None else column.enum_values

            definition = await column.validate_model_rule()
            if isinstance(definition, Error):
                return definition
            for idx, row in enumerate(table.rows):
                validated = await db.validate_row(table_name, row, exclude_row=idx)
                if isinstance(validated, Error):
                    return validated
            if column_name == table.primary_key:
                table.primary_key = column.name
            await db.save()

            return {
                "status": "success",
                "columns": table.columns,
            }

    @mcp.tool()
    async def update_db_table_row(
        pronto_id: ProntoId,
        table_name: str,
        primary_key_column_row_value: Any,
        items: List[Item],
    ):
        """
        Update one row by primary_key_column_row_value. Supply the cells to change as items
        containing column_name and value. The row retains its primary key. Returns the saved row in
        column order.
        """
        async with DBFile.for_update(pronto_id) as db:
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
                if item.column_name not in {column.name for column in table.columns}:
                    return Error(message=f"Unknown column {item.column_name}")
                row_dict[item.column_name] = item.value
            row_dict[primary_key_column_name] = primary_key_column_row_value
            row_dict["pk"] = row[0]
            updated_row = await db.validate_row(
                table_name=table_name,
                row=[row_dict.get(col.name, row[idx]) for idx, col in enumerate(table.columns)],
                exclude_row=row_index,
            )
            if isinstance(updated_row, Error):
                return updated_row

            table.rows[row_index] = updated_row
            await db.save()

            return {
                "status": "success",
                "message": "updated the row successfully",
                "row": updated_row,
            }
