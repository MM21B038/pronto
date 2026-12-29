"""
Task class for operations and management
"""

import json
import secrets
import string
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional, Literal
from filelock import AsyncSoftFileLock
from pydantic import BaseModel, ConfigDict, Field, field_validator
from ..storage import write_json
from ..custom_type import ProntoId, TableId
from settings import DB_DIR, EXT

OnDelete = Literal["cascade", "keep"]
DataType = Literal["string", "integer", "enum", "bool"]

def _hide_internal_fields(schema: Dict[str, Any]) -> None:
    schema.get("properties", {}).pop("table_key", None)
    schema.get("properties", {}).pop("id", None)
    schema.get("properties", {}).pop("columns", None)
    schema.get("properties", {}).pop("rows", None)
    schema.get("properties", {}).pop("next_pk", None)

def _generate_unique_id() -> TableId:
    """
    Generate a unique ID for a task with `pronto_` as prefix.
    """
    alphabet = string.ascii_letters + string.digits
    return f"table_{''.join(secrets.choice(alphabet) for _ in range(6))}"

def values_equal(left: Any, right: Any) -> bool:
    return type(left) is type(right) and left == right


async def _check_data_type(data_type: DataType, value: Optional[Any]=None, enum_values: List[Any] = None):
    if value is None:
        return True
    if data_type == "enum":
        return any(values_equal(value, option) for option in enum_values or [])
    return type(value) is {"integer": int, "string": str, "bool": bool}[data_type]

class Error(BaseModel):
    """
    Not Exist Error
    """
    status: str = "failed"
    message: Any

class Column(BaseModel):
    """
    Column Definition
    """
    name: str = Field(..., description="Name of the column")
    data_type: DataType = Field(..., description="Data type of the column")
    not_null: bool = Field(default=False, description="Whether NULL values are disallowed")
    unique: bool = Field(default=False, description="Should contain unique values")
    default_value: Optional[Any] = Field(default=None, description="Any default value to keep")
    enum_values: Optional[List[Any]] = Field(default=None, description="List of options required if data_type was enum")

    @classmethod
    async def create_default_pk(cls):
        """
        creates default pk
        """
        return Column(
            name="pk",
            data_type="integer",
            not_null=True,
            unique=True,
            default_value=-1
        )

    async def validate_comparison_value(self, value: Any) -> Error | None:
        if not await _check_data_type(self.data_type, value, self.enum_values):
            return Error(message=f"Value {value!r} does not match column {self.name} of type {self.data_type}")
        return None

    async def validate_model_rule(self):
        """
        validating model inner rules
        """
        if self.data_type == "enum" and (
            not self.enum_values or any(type(option) not in (str, int, bool, float) for option in self.enum_values)
        ):
            return Error(message=f"Column {self.name} requires scalar enum values")
        if self.default_value is not None:
            if not await _check_data_type(data_type=self.data_type, value=self.default_value, enum_values=self.enum_values):
                return Error(
                    message=(
                        f"default_value:{self.default_value} doesn't align with column:{self.name} "
                        f"data_type:{self.data_type} provided"
                    )
                )
        return self

class Item(BaseModel):
    """
    Table item
    """
    column_name: str = Field(..., description="Name of the column")
    value: Any = Field(..., description="Value of the cell of that column to assign")

def _initial_next_pk(data: dict[str, Any]) -> int:
    """Recover the allocation counter when reading a table saved without one."""
    rows = data["rows"]
    columns = data["columns"]
    if columns and columns[0].name == "pk":
        return max((row[0] for row in rows), default=0) + 1
    # add_pk_column_if_not_exist numbers these legacy rows starting at one.
    return len(rows) + 1


class Table(BaseModel):
    """
    Table
    """
    model_config = ConfigDict(json_schema_extra=_hide_internal_fields)
    table_key: TableId = Field(default_factory=lambda: _generate_unique_id())
    name: str = Field(..., description="Name of the column")
    columns: List[Column] = Field(
        default_factory=list,
        description=(
            "List of Column Definition"
            "You cannot make add or delete the default column `pk` which will be created automatically"
            "where `pk` was the default column with data_type as integer, sequential integer as value as index and default primary_key column of the table"
        )
    )
    primary_key: Optional[str] = Field(
        default='pk',
        description=(
            "Name of the single column name to keep as primary key"
            "By default `pk` auto generated column that always exist will be as primary key and was the index with value as sequential integer"
            "Highgly optimized to keep primary_key as 'pk' and will be recommended one and default"
        )
    )
    rows: List[List[Any]] = Field(default_factory=list)
    next_pk: int = Field(default_factory=_initial_next_pk, ge=1)

    async def add_pk_column_if_not_exist(self):
        """
        add pk column if not exist
        """
        if self.columns and self.columns[0].name == "pk":
            return
        self.columns.insert(0, await Column.create_default_pk())
        for idx, row in enumerate(self.rows, start=1):
            row.insert(0, idx)

    async def get_primary_key_index(self):
        """
        get primary key index
        """
        if self.primary_key == "pk":
            return 0
        for idx, col in enumerate(self.columns):
            if col.name == self.primary_key:
                return idx
        return -1

    async def get_primary_key_column(self):
        """
        get primary key index
        """
        for col in self.columns:
            if col.name == self.primary_key:
                return col
        return -1

    async def find_column_index(self, column_name: str):
        """
        find column index if exist
        """
        for idx, col in enumerate(self.columns):
            if col.name == column_name:
                return idx
        return Error(
            message=f"no such column name:{column_name} exist in table:{self.name}"
        )

    async def find_column(self, column_name: str):
        """
        find column if exist
        """
        for col in self.columns:
            if col.name == column_name:
                return col
        return Error(
            message=f"no such column name:{column_name} exist in table:{self.name}"
        )

    async def find_row_index_with_value(self, column_name: str, value: Any):
        column_index = await self.find_column_index(column_name)
        if isinstance(column_index, Error):
            return column_index
        error = await self.columns[column_index].validate_comparison_value(value)
        if error is not None:
            return error
        for idx, row in enumerate(self.rows):
            if values_equal(row[column_index], value):
                return idx
        return Error(message=f"No matching row for {value!r} in column {column_name} of table {self.name}")

    async def get_new_pk_column_value(self):
        """
        get the next/new pk value
        """
        if len(self.columns) == 0 or self.columns[0].name != "pk":
            await self.add_pk_column_if_not_exist()
        return self.next_pk

    async def get_total_null_values(self, column_name: str):
        """
        returns total no of null values in that column
        """
        column_index = await self.find_column_index(column_name=column_name)
        if isinstance(column_index, Error):
            return column_index

        if self.columns[column_index].not_null:
            return 0

        total = 0
        for row in self.rows:
            if row[column_index] is None:
                total += 1
        return total

    async def get_enum_data_type_column_data_summary(self):
        """
        Enum data type column data summary
        """
        summary = {}
        for idx, column in enumerate(self.columns):
            if column.data_type == "enum":
                data = {}
                for row in self.rows:
                    if row[idx] not in data:
                        data[row[idx]] = 1
                    else:
                        data[row[idx]] += 1
                summary[column.name] = data
        return summary
                    

class Cell(BaseModel):
    """
    Table Cell
    """
    column_name: str = Field(..., description="Name of the column")
    row_pk_value: Any = Field(..., description="pk column value of the row")
    value: Any = Field(..., description="Value of the cell of that column to assign")

    async def find_coordinate(self, table: Table):
        """
        validating model inner rules
        """
        column_index = await table.find_column_index(column_name=self.column_name)
        if isinstance(column_index, Error):
            return column_index

        row_index = await table.find_row_index_with_value(column_name=table.primary_key, value=self.row_pk_value)
        if isinstance(row_index, Error):
            return row_index

        return [row_index, column_index]


class DBFile(BaseModel):
    """
    Task File
    """
    model_config = ConfigDict(extra="allow")
    pronto_id: ProntoId
    tables: List[Table] = Field(default_factory=list)

    @field_validator("tables", mode="before")
    @classmethod
    def normalize_tables(cls, value):
        return [] if value is None else value

    @staticmethod
    def _write_lock(pronto_id: ProntoId):
        # All tables in this workspace are replaced together in a single JSON file.
        return AsyncSoftFileLock(DB_DIR / f"{pronto_id}.lock")

    @classmethod
    @asynccontextmanager
    async def for_update(cls, pronto_id: ProntoId):
        """Hold the workspace lock from loading the snapshot through saving it."""
        async with cls._write_lock(pronto_id):
            yield await cls.from_config(pronto_id)

    @classmethod
    async def init(
        cls,
        pronto_id: ProntoId,
    ):
        """
        init file
        """
        path = DB_DIR / (pronto_id + EXT)
        async with cls._write_lock(pronto_id):
            write_json(path, cls(pronto_id=pronto_id).model_dump_json(indent=4), create=True)

    @classmethod
    async def unlink(cls, pronto_id: ProntoId):
        """
        unlink task file
        """
        path = DB_DIR / (pronto_id + EXT)
        async with cls._write_lock(pronto_id):
            path.unlink(missing_ok=True)

    @classmethod
    async def from_config(cls, pronto_id: ProntoId):
        """
        Loading from config
        """
        if (DB_DIR / (pronto_id + EXT)).exists():
            with open(DB_DIR / (pronto_id + EXT), "r", encoding="utf-8") as f:
                data = json.load(f)
                return DBFile(**data)
        return Error(
            message=(
                f"`{pronto_id}` pronto_id does not exist,"
                "please recheck and provide correct id"
                "or init_pronto first If not."
            )
        )

    async def save(self):
        """
        Save the task to the corresponding JSON file.
        """
        write_json(DB_DIR / (self.pronto_id + EXT), self.model_dump_json(indent=4))

    async def get_table_index(self, table_name: str):
        """
        get table index
        """
        for idx, table in enumerate(self.tables):
            if table.name == table_name:
                return idx
        return Error(message=f"No table with name:{table_name} exist")

    async def get_table(self, table_name: str):
        """
        return table model
        """
        for table in self.tables:
            if table.name == table_name:
                return table
        return Error(message=f"No table with name:{table_name} exist")

    async def _validate_unique_value(self, table: Table, column: Column, value: Any, exclude_row: int | None = None):
        """
        check was value unique
        """
        if value is None or not column.unique:
            return True

        if table.name not in [t.name for t in self.tables]:
            return Error(
                message=f"table with name:{table.name} not exist in db with pronto_id:{self.pronto_id}"
            )

        if column.name not in [c.name for c in table.columns]:
            return Error(
                message=f"column with name:{column.name} not exist in table:{table.name}"
            )

        column_index = await table.find_column_index(column_name=column.name)
        for idx, row in enumerate(table.rows):
            if idx != exclude_row and values_equal(row[column_index], value):
                return Error(
                    message=f"No duplicate values allowed for column:{column.name}, value provided {value} already exist"
                )
        return True

    async def validate_row(self, table_name: str, row: List[Any], exclude_row: int | None = None):
        """
        validate row as per columns config
        """
        table_index = await self.get_table_index(table_name=table_name)
        if isinstance(table_index, Error):
            return table_index
        table = self.tables[table_index]

        errors = []
        for idx, col in enumerate(table.columns):
            value = row[idx]

            if not await _check_data_type(data_type=col.data_type, value=value, enum_values=col.enum_values):
                errors.append(Error(message=f"data_type error for column:{col.name}, provided value:{value} and correct data_type:{col.data_type}"))

            if col.not_null and value is None:
                errors.append(Error(message=f"value not provided for column:{col.name} which doesn't allow NULL/none value"))

            unique = await self._validate_unique_value(table=table, column=col, value=value, exclude_row=exclude_row)
            if isinstance(unique, Error):
                errors.append(unique)

        if errors:
            return Error(
                message=[error.message for error in errors]
            )
        return row

    async def add_row(self, table_name: str, items: List[Item]):
        """
        add new row
        """
        table_index = await self.get_table_index(table_name=table_name)
        if isinstance(table_index, Error):
            return table_index
        table = self.tables[table_index]

        row_dict = {}
        for item in items:
            if item.column_name not in {column.name for column in table.columns}:
                return Error(message=f"Unknown column {item.column_name}")
            row_dict[item.column_name] = item.value
        row_dict["pk"] = await table.get_new_pk_column_value()

        row = await self.validate_row(
            table_name=table_name,
            row=[row_dict.get(col.name, col.default_value) for col in table.columns]
        )
        if isinstance(row, list):
            table.rows.append(row)
            table.next_pk += 1
        return row

    async def add_column(self, table_name: str, column: Column, exist_row_value: Optional[Any]=None):
        """
        add new column
        """
        table = await self.get_table(table_name=table_name)
        if isinstance(table, Error):
            return table

        exist = await table.find_column(column_name=column.name)
        if not isinstance(exist, Error):
            return Error(
                message="provided column with same name already exist"
            )

        definition = await column.validate_model_rule()
        if isinstance(definition, Error):
            return definition
        if exist_row_value is None:
            exist_row_value = column.default_value
        if not await _check_data_type(column.data_type, exist_row_value, column.enum_values):
            return Error(message=f"Invalid existing row value for column {column.name}")
        if table.rows and column.not_null and exist_row_value is None:
            return Error(message=f"Existing rows require a value for column {column.name}")
        if len(table.rows) > 1 and column.unique and exist_row_value is not None:
            return Error(message=f"Existing rows require distinct values for column {column.name}")

        table.columns.append(column)
        for row in table.rows:
            row.append(exist_row_value)
        return table
