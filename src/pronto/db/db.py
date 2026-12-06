"""
Task class for operations and management
"""

import json
import secrets
import string
from typing import Any, Dict, List, Optional, Literal, Union
from pydantic import BaseModel, ConfigDict, Field
from settings import DB_DIR, EXT

IdType = Literal["table", "subsection", "todo"]
OnDelete = Literal["cascade", "keep"]
DataType = Literal["string", "integer", "enum", "bool"]

def _hide_internal_fields(schema: Dict[str, Any]) -> None:
    schema.get("properties", {}).pop("table_key", None)
    schema.get("properties", {}).pop("id", None)
    schema.get("properties", {}).pop("columns", None)
    schema.get("properties", {}).pop("rows", None)

def _generate_unique_id(idtype: IdType = "todo"):
    """
    Generate a unique ID for a task with `pronto_` as prefix.
    """
    alphabet = string.ascii_letters + string.digits
    return f"{idtype}_{''.join(secrets.choice(alphabet) for _ in range(6))}"

async def _check_data_type(data_type: DataType, value: Optional[Any]=None, enum_values: List[Any] = None):
    if value is None:
        return True
    if data_type == "integer" and isinstance(value, int):
        return True
    if data_type == "string" and isinstance(value, str):
        return True
    if data_type == "bool" and not isinstance(value, int) and isinstance(value, bool):
        return True
    if data_type == "enum" and enum_values is not None:
        return True
    return False

class Error(BaseModel):
    """
    Not Exist Error
    """
    status: str = "failed"
    message: Any

class SecondaryKey(BaseModel):
    """
    secondary key config
    """
    name: str = Field(..., description="Name of this secondary key as a column name")
    table_name: str = Field(
        ...,
        description=(
            "Name of the other table to which have to establish relationship with, "
            "will use the primary key value of this column as a secondary key"
        )
    )
    on_delete: OnDelete = Field(default="cascade", description="On delete operation")

class Column(BaseModel):
    """
    Column Definition
    """
    name: str = Field(..., description="Name of the column")
    data_type: DataType = Field(..., description="Data type of the column")
    not_null: bool = Field(default=False, description="Whether NULL values are disallowed")
    unique: bool = Field(default=False, description="Should contain unique values")
    default_value: Optional[Any] = Field(default=None, description="Any default value to keep")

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

    async def validate_model_rule(self):
        """
        validating model inner rules
        """
        if self.default_value is not None:
            if not await _check_data_type(data_type=self.data_type, value=self.default_value):
                return Error(
                    message=(
                        f"default_value:{self.default_value} doesn't align with column:{self.name} "
                        f"data_type:{self.data_type} provided"
                    )
                )
        return self

class Row(BaseModel):
    """
    Table Row
    """
    item: List[Any] = Field(default_factory=list)

class Item(BaseModel):
    """
    Table item
    """
    column_name: str = Field(..., description="Name of the column")
    value: str = Field(..., description="Value of the cell of that column to assign")

class Table(BaseModel):
    """
    Table
    """
    model_config = ConfigDict(json_schema_extra=_hide_internal_fields)
    table_key: str = Field(default_factory=lambda: _generate_unique_id("table"))
    name: str = Field(..., description="Name of the column")
    columns: List[Union[Column, SecondaryKey]] = Field(
        default_factory=list,
        description=(
            "List of Column Definition or add Column as Secondary Key."
            "- Secondary Key column as to relate with other table to make operations easy and powerful."
            "You cannot make add or delete the default column that will be created automatically with name `pk`"
            "where `pk` was the default sequential integer as value and index column and was the primary key"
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
    rows: List[Row] = Field(default_factory=list)

    async def add_pk_column_if_not_exist(self):
        """
        add pk column if not exist
        """
        pk_column = await Column.create_default_pk()
        if len(self.columns) == 0:
            self.columns.append(pk_column)
        elif isinstance(self.columns[0], SecondaryKey) or self.columns[0] != pk_column:
            self.columns = [pk_column] + self.columns

        idx = 1
        for row in self.rows:
            row = [idx] + row
            idx += 1
        return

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

    async def _find_row_idx_with_value(self, value: Any,  column_name: Optional[str] = None, column_index: Optional[int] = None):
        """
        find row idx with value
        """
        if column_index is None and column_name is not None:
            column_index = await self.find_column_index(column_name=column_name)
            if isinstance(column_index, Error):
                return column_index
        elif column_name is None and column_index is None:
            return Error(
                message="Neither of column_name and column_index was provided"
            )
        for idx, row in enumerate(self.rows):
            if row.item[column_index] == value:
                return idx
        return Error(
            message=f"No such value:{value} exist in table:{self.name} and column:{self.columns[column_index]}"
        )

    async def find_row_index_with_value(self, column_name: str, value: Any):
        """
        find row index if exist
        """
        column_index = await self.find_column_index(column_name=column_name)
        if isinstance(column_index, Error):
            return column_index

        data_type = self.columns[column_index].data_type
        if not await _check_data_type(data_type=data_type, value=value):
            return Error(
                message=(
                    f"column with name:{column_name} exist but the provided value:{value} type doesn't match"
                    f"with column data_type:{data_type}"
                )
            )

        return await self._find_row_idx_with_value(value=value, column_index=column_index)

    async def get_new_pk_column_value(self):
        """
        get the next/new pk value
        """
        if len(self.columns) == 0 or isinstance(self.columns[0], SecondaryKey) or self.columns[0].name != "pk":
            await self.add_pk_column_if_not_exist()
        return self.rows[-1].item[0] + 1 if len(self.rows) != 0 else 1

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
            if row.item[column_index] is None:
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
                    if row.item[idx] not in data:
                        data[row.item[idx]] = 1
                    else:
                        data[row.item[idx]] += 1
                summary[column.name] = data
        return summary
                    

class Cell(BaseModel):
    """
    Table Cell
    """
    column_name: str = Field(..., description="Name of the column")
    row_pk_value: Any = Field(..., description="pk column value of the row")
    value: str = Field(..., description="Value of the cell of that column to assign")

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
    pronto_id: str
    title: str
    description: str
    tags: Optional[List[str]] = Field(default_factory=list, description="List of tags for pronto")
    tables: Optional[List[Table]] = Field(default_factory=list, description="List of tables")

    @classmethod
    async def init(
        cls,
        pronto_id: str,
        title: str,
        description: str,
        tags: Optional[List[str]] = None
    ):
        """
        init file
        """
        (DB_DIR / (pronto_id + EXT)).touch(exist_ok=True)
        await DBFile(
            pronto_id=pronto_id,
            title=title,
            description=description,
            tags=tags or [],
        ).save()

    @classmethod
    async def unlink(cls, pronto_id: str):
        """
        unlink task file
        """
        path = DB_DIR / (pronto_id + EXT)
        if path.exists():
            path.unlink()

    @classmethod
    async def from_config(cls, pronto_id):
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
        (DB_DIR / (self.pronto_id + EXT)).write_text(self.model_dump_json(indent=4), encoding="utf-8")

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

    async def _validate_secondary_value_type_and_exist(self, column:SecondaryKey, value: Any):
        """
        check secondary value data typea and exist
        """
        table = await self.get_table(table_name=column.table_name)
        if isinstance(table, Error):
            return table

        primary_key_column = await table.get_primary_key_column()
        data_type = primary_key_column.data_type
        if not _check_data_type(data_type=data_type, value=value):
            return Error(
                message=f"data type error, value should be of type:{data_type} where given value:{value}"
            )

        exist = await table.find_row_index_with_value(value=value, column_name=primary_key_column.name)
        if isinstance(exist, Error):
            return exist

        return True

    async def _validate_unique_value(self, table: Table, column: Column, value: Any):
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
        for row in table.rows:
            if row.item[column_index] == value:
                return Error(
                    message=f"No duplicate values allowed for column:{column.name}, value provided {value} already exist"
                )
        return True

    async def validate_row(self, table_name: str, row: Row):
        """
        validate row as per columns config
        """
        table_index = await self.get_table_index(table_name=table_name)
        if isinstance(table_index, Error):
            return table_index
        table = self.tables[table_index]

        errors = []
        for idx, col in enumerate(table.columns):
            value = row.item[idx]

            if isinstance(col, SecondaryKey):
                exist = await self._validate_secondary_value_type_and_exist(column=col, value=value)
                if isinstance(exist, Error):
                    errors.append(exist)

            if not await _check_data_type(data_type=col.data_type, value=value):
                errors.append(Error(message=f"data_type error for column:{col.name}, provided value:{value} and correct data_type:{col.data_type}"))

            if col.not_null and value is None:
                errors.append(Error(message=f"value not provided for column:{col.name} which doesn't allow NULL/none value"))

            unique = await self._validate_unique_value(table=table, column=col, value=value)
            if isinstance(unique, Error):
                errors.append(unique)

        if errors:
            return Error(
                message=Error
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
            row_dict[item.column_name] = item.value
        row_dict["pk"] = await table.get_new_pk_column_value()

        row = await self.validate_row(
            table_name=table_name,
            row=Row(item=[row_dict.get(col.name) if row_dict.get(col.name) is not None else col.default_value for col in table.columns])
        )
        if isinstance(row, Row):
            table.rows.append(row)
        return row

    async def add_column(self, table_name: str, column: Union[Column, SecondaryKey], exist_row_value: Optional[Any]=None):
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

        if isinstance(column, Column) and not await _check_data_type(data_type=column.data_type, value=exist_row_value):
            return Error(
                message=(
                    f"provided exist_row_value:{exist_row_value} type doesn't match with the column data_type:{column.data_type}"
                )
            )

        if isinstance(column, Column):
            table.columns.append(column)
            for row in table.rows:
                row.item.append(exist_row_value)
            return table

        sec_table = await self.get_table(table_name=column.table_name)
        if isinstance(sec_table, Error):
            return sec_table

        sec_table_pk_index = await sec_table.get_primary_key_index()
        sec_table_pk_column = sec_table.columns[sec_table_pk_index]
        if not await _check_data_type(data_type=sec_table.columns[sec_table_pk_index].data_type, value=exist_row_value):
            return Error(
                message=(
                    f"provided exist_row_value:{exist_row_value} type doesn't match with the related"
                    f"table primary_key column data_type:{sec_table_pk_column.data_type}"
                    f"of the associated related table:{sec_table.name} primary_key column:{sec_table_pk_column}"
                )
            )

        exist = False
        for row in sec_table.rows:
            if row.item[sec_table_pk_index] == exist_row_value:
                exist = True
                break

        if not exist:
            return Error(
                message=(
                    f"provided exist_row_value:{exist_row_value} doesn't match any of the with value"
                    f"of the associated related table:{sec_table.name} primary_key column:{sec_table_pk_column}"
                )
            )

        table_index = await self.get_table_index(table_name=table_name)
        if isinstance(table_index, Error):
            return table_index

        table = self.tables[table_index]
        table.columns.append(column)
        for row in table.rows:
            row.item.append(exist_row_value)
        return table
