"""
get_* MCP tools for db operations.
"""

from typing import Any, List, Optional, Union
from pydantic import BaseModel, Field
from fastmcp import FastMCP
from .db import DBFile, Error

class Filter(BaseModel):
    column_name: str = Field(..., description="Name of the column on which you have to apply this filter")
    values_in: Union[Any, List[Any]] = Field(..., description="single value or list of value you are serching for")

async def _filter_rows(column_index: int, rows: List[List[Any]], values_in: List[Any]):
    return [row for row in rows if row[column_index] in values_in]

async def register_get_db_tool(mcp: FastMCP) -> None:
    """
    Register the get db tool with the FastMCP instance.
    """

    @mcp.tool()
    async def get_db_tables(
        pronto_id: str,
    ):
        """
        Returns name of all tables
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        return {
            "status": "success",
            "tables": [table.name for table in db.tables],
        }

    @mcp.tool()
    async def get_db_table_info(
        pronto_id: str,
        table_name: str,
    ):
        """
        Returns table info including:
        - columns definition
        - total no of rows
        - null counts for each column
        - data distribution of each enum data type columns
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        table = await db.get_table(table_name=table_name)
        if isinstance(table, Error):
            return table

        return {
            "status": "success",
            "columns": table.columns,
            "total_no_of_rows": len(table.rows),
            "null_counts": [
                {
                    column.name: await table.get_total_null_values(column.name)
                }
                for column in table.columns
            ],
            "enum_columns_summary": await table.get_enum_data_type_column_data_summary(),
        }

    @mcp.tool
    async def get_db_table_rows(
        pronto_id: str,
        table_name: str,
        head: Optional[bool] = True,
        limit: Optional[int] = 20
    ):
        """
        Returns top n or last n rows of the table
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        table = await db.get_table(table_name=table_name)
        if isinstance(table):
            return table

        rows = table.rows
        filtered_rows = rows[:max(1, min(50, limit))] if head else rows[-1*max(1, min(50, limit)):]
        return {
            "status": "success",
            "rows": filtered_rows,
        }

    @mcp.tool
    async def get_db_table_rows_with_filter(
        pronto_id: str,
        table_name: str,
        filters: List[Filter],
        head: Optional[bool] = True,
        limit: Optional[int] = 20
    ):
        """
        returns all rows of the table whose column value exact matches in the provided list of values in values_in
        for multiple filter provided it will return the rows matches all provided filter
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        table = await db.get_table(table_name=table_name)
        if isinstance(table):
            return table

        errors = []
        filtered_rows = []
        for idx, filter in enumerate(filters):
            column_index = await table.find_column_index(column_name=filter.column_name)
            if isinstance(column_index, Error):
                errors.append(column_index)
                continue

            values_in = filter.values_in
            if not isinstance(values_in, List):
                values_in = [values_in]

            filtered_rows = await _filter_rows(
                column_index=column_index,
                rows=filtered_rows if idx != 0 else table.rows,
                values_in=values_in
            )

        filtered_rows = filtered_rows[:max(1, min(50, limit))] if head else filtered_rows[-1*max(1, min(50, limit)):]
        return {
            "status": "success",
            "rows": filtered_rows or "No matching rows with the provided filtes",
        }
