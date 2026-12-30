"""
get_* MCP tools for db operations.
"""

from itertools import islice
from typing import Annotated, Any, List, Optional, Union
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
        column, and typed value/count records for each enum column. Use columns to interpret the positional values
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

    @mcp.tool()
    async def get_db_table_rows(
        pronto_id: ProntoId,
        table_name: str,
        head: Optional[bool] = True,
        limit: Optional[int] = 20,
        filters: list[Filter] | None = None,
        cursor: Annotated[int, Field(strict=True, ge=1)] | None = None,
    ):
        """Read a page of rows in stored order, optionally matching every filter.
        Each values_in accepts one typed value or a list of alternatives. Pages contain up
        to 50 rows (default 20). Start at the front or pass head=false to start at the end.
        Pass next_cursor as cursor with the same table, filters, and direction to continue.
        A null next_cursor marks the end. Restart if the cursor row has since been deleted.
        """
        db = await DBFile.from_config(pronto_id)
        if isinstance(db, Error):
            return db

        table = await db.get_table(table_name=table_name)
        if isinstance(table, Error):
            return table

        criteria = []
        for condition in filters or []:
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

        rows = iter(table.rows) if head else reversed(table.rows)
        if cursor is not None:
            for row in rows:
                if values_equal(row[0], cursor):
                    break
            else:
                return Error(message="Cursor row is missing from this table. Restart pagination.")

        matches = (
            row for row in rows
            if all(any(values_equal(row[index], value) for value in values) for index, values in criteria)
        )
        page_size = max(1, min(50, 20 if limit is None else limit))
        page = list(islice(matches, page_size))
        next_cursor = page[-1][0] if next(matches, None) is not None else None
        if not head:
            page.reverse()
        return {"status": "success", "rows": page, "next_cursor": next_cursor}
