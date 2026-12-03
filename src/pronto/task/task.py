"""
Task class for operations and management
"""

import json
import secrets
import string
from typing import Any, Dict, List, Optional, Literal
from pydantic import BaseModel, ConfigDict, Field
from fastmcp.types import Textarea
from settings import TASK_DIR, EXT

TodoStatus = Literal["pending", "in_progress", "completed"]
IdType = Literal["section", "subsection", "todo"]

def _hide_internal_fields(schema: Dict[str, Any]) -> None:
    schema.get("properties", {}).pop("section_key", None)
    schema.get("properties", {}).pop("subsection_key", None)

def _generate_unique_id(idtype: IdType = "todo"):
    """
    Generate a unique ID for a task with `pronto_` as prefix.
    """
    alphabet = string.ascii_letters + string.digits
    return f"{idtype}_{''.join(secrets.choice(alphabet) for _ in range(6))}"

class Todo(BaseModel):
    """
    Todo class for task todos.
    """
    todo_key: str = Field(default_factory=_generate_unique_id)
    value: str = Field(..., description="Value of the todo")
    status: TodoStatus = Field(default="pending", description="Status of the todo")

class SubSection(BaseModel):
    """
    SubSection class for task subsections.
    """
    model_config = ConfigDict(json_schema_extra=_hide_internal_fields)
    subsection_key: str = Field(default_factory=lambda: _generate_unique_id("subsection"))
    title: str = Field(..., description="Title of the subsection")
    content: Textarea = Field(..., description="Content of the subsection")

class Section(BaseModel):
    """
    Section class for task sections.
    """
    model_config = ConfigDict(json_schema_extra=_hide_internal_fields)
    section_key: str = Field(default_factory=lambda: _generate_unique_id("section"))
    title: str = Field(..., description="Title of the section")
    content: Textarea = Field(..., description="Content of the section")
    subsections: Optional[List[SubSection]] = Field(default=[], description="List of subsections in the section")

class Report(BaseModel):
    """
    Report class for task reports.
    """
    title: Optional[str] = Field(default=None, description="Title of the report")
    description: Optional[Textarea] = Field(default=None, description="Description of the report")
    sections: Optional[List[Section]] = Field(default=[], description="List of sections in the report")
    conclusion: Optional[Textarea] = Field(default=None, description="Conclusion of the report")

class TaskFile(BaseModel):
    """
    Task File
    """
    proto_id: str
    title: str
    description: str
    tags: Optional[List[str]] = Field(default=[], description="List of tags for the task")
    plan: Optional[Textarea] = Field(default=None, description="Plan for the task")
    todo: Optional[List[Todo]] = Field(default=[], description="List of todos for the task")
    report: Optional[Report] = Field(default=None, description="Report for the task")

    @classmethod
    async def from_file(cls, proto_id: str):
        """
        Load the task from the corresponding JSON file.
        """
        with open(TASK_DIR / (proto_id + EXT), "r", encoding="utf-8") as f:
            data = json.load(f)
            return TaskFile(**data)

    @classmethod
    async def init(
        cls,
        proto_id: str,
        title: str,
        description: str,
        tags: Optional[List[str]] = None
    ):
        """
        init file
        """
        task_file_path = (TASK_DIR / (proto_id + EXT)).touch(exist_ok=True)
        post = {
            "proto_id": proto_id,
            "title": title,
            "description": description,
            "tags": tags or [],
            "plan": None,
            "todo": [],
            "report": None,
        }

        with open(task_file_path, "w", encoding="utf-8") as f:
            json.dump(post, f, ensure_ascii=False, indent=4)


class Task:
    """
    Task class for Pronto.
    """

    def __init__(self, proto_id: str):
        self.proto_id = proto_id
        self.task_file_path = TASK_DIR / (proto_id + EXT)
        self.task: Optional[TaskFile] = None

    def exists(self) -> bool:
        """
        Check if the task file exists.
        """
        return self.task_file_path.exists()

    async def load(self):
        """
        Load the task from the corresponding json file.
        """
        self.task = await TaskFile.from_file(self.proto_id)

    async def save(self):
        """
        Save the task to the corresponding JSON file.
        """
        if self.task is None:
            raise ValueError("Task is not loaded.")
        with open(self.task_file_path, "w", encoding="utf-8") as f:
            json.dump(self.task.model_dump(), f, ensure_ascii=False, indent=4)
