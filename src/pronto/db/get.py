"""
get_* MCP tools for db operations.
"""

from typing import Any, List, Optional, Union
from pydantic import BaseModel, Field
from fastmcp import FastMCP
from ..custom_type import ProntoId
from .db import DBFile, Error, values_equal

class Filter(BaseModel):
    column_name: str = Field(..., description="Name of the column on which you have to apply this filter")
    values_in: Union[Any, List[Any]] = Field(..., description="single value or list of value you are serching for")

async def register_get_db_tool(mcp: FastMCP) -> None:
    """
    Register the get db tool with the FastMCP instance.
    """

    @mcp.tool()
    async def get_db_tables(
        pronto_id: ProntoId,
    ):
        """
        List the names of all database tables in the workspace. Use a name from tables with
        get_db_table_info or the row and column tools.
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
        pronto_id: ProntoId,
        table_name: str,
    ):
        """
        Inspect a named table's column definitions in row order, total row count, null counts by
        column, and value counts for enum columns. Use columns to interpret the positional values
        returned by row queries.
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
        pronto_id: ProntoId,
        table_name: str,
        head: Optional[bool] = True,
        limit: Optional[int] = 20
    ):
        """
        Read the first rows in a table, or the last rows with head=false. The default limit is 20
        and the effective limit is 1 to 50. Returns rows in stored order with values in column
        order.
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        table = await db.get_table(table_name=table_name)
        if isinstance(table, Error):
            return table

        rows = table.rows
        limit = 20 if limit is None else limit
        filtered_rows = rows[:max(1, min(50, limit))] if head else rows[-1*max(1, min(50, limit)):]
        return {
            "status": "success",
            "rows": filtered_rows,
        }

    @mcp.tool
    async def get_db_table_rows_with_filter(
        pronto_id: ProntoId,
        table_name: str,
        filters: List[Filter],
        head: Optional[bool] = True,
        limit: Optional[int] = 20
    ):
        """
        Find rows that satisfy every filter. For each column_name, values_in accepts a single value
        or a list of alternatives. Values must match the column type. An empty filter list selects
        all rows before the limit is applied.

        Returns the first matches by default or the last with head=false, in stored order. The
        default limit is 20 and the effective limit is 1 to 50. A valid query with no matches
        returns an empty rows list.
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        table = await db.get_table(table_name=table_name)
        if isinstance(table, Error):
            return table

        criteria = []
        for condition in filters:
            column_index = await table.find_column_index(condition.column_name)
            if isinstance(column_index, Error):
                return column_index
            column = table.columns[column_index]
            values = condition.values_in
            if not isinstance(values, list):
                values = [values]
            for value in values:
                error = await column.validate_comparison_value(value)
                if error is not None:
                    return error
            criteria.append((column_index, values))

        filtered_rows = table.rows
        for column_index, values in criteria:
            filtered_rows = [
                row for row in filtered_rows
                if any(values_equal(row[column_index], value) for value in values)
            ]

        limit = 20 if limit is None else limit
        filtered_rows = filtered_rows[:max(1, min(50, limit))] if head else filtered_rows[-1*max(1, min(50, limit)):]
        return {
            "status": "success",
            "rows": filtered_rows,
        }
