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

class Error(BaseModel):
    """
    Not Exist Error
    """
    status: str = "failed"
    message: str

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
    subsections: Optional[List[SubSection]] = Field(default_factory=list, description="List of subsections in the section")

    async def find_subsection_index(self, subsection_key: str):
        """
        find section index using section_key
        """
        for idx, s in enumerate(self.subsections):
            if s.subsection_key == subsection_key:
                return idx
        return Error(
            message=(
                f"Sub-Section with subsection_key `{subsection_key}` does not exist."
                "Please recheck subsection_key, section_key and `pronto_id` correctly assiciated"
            )
        )

class Report(BaseModel):
    """
    Report class for task reports.
    """
    title: Optional[str] = Field(default=None, description="Title of the report")
    description: Optional[Textarea] = Field(default=None, description="Description of the report")
    sections: Optional[List[Section]] = Field(default_factory=list, description="List of sections in the report")
    conclusion: Optional[Textarea] = Field(default=None, description="Conclusion of the report")

    async def find_section_index(self, section_key: str):
        """
        find section index using section_key
        """
        for idx, s in enumerate(self.sections):
            if s.section_key == section_key:
                return idx
        return Error(
            message=(
                f"Section with section_key `{section_key}` does not exist."
                "Please recheck section_key and should be"
                "associated with correct `pronto_id`."
            )
        )

class TaskFile(BaseModel):
    """
    Task File
    """
    pronto_id: str
    title: str
    description: str
    tags: Optional[List[str]] = Field(default_factory=list, description="List of tags for the task")
    plan: Optional[Textarea] = Field(default=None, description="Plan for the task")
    todo: Optional[List[Todo]] = Field(default_factory=list, description="List of todos for the task")
    report: Optional[Report] = Field(default_factory=Report, description="Report for the task")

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
        (TASK_DIR / (pronto_id + EXT)).touch(exist_ok=True)
        post = {
            "pronto_id": pronto_id,
            "title": title,
            "description": description,
            "tags": tags or [],
            "plan": None,
            "todo": [],
            "report": Report().model_dump(),
        }

        (TASK_DIR / (pronto_id + EXT)).write_text(json.dumps(post, ensure_ascii=False, indent=4), encoding="utf-8")

    @classmethod
    async def unlink(cls, pronto_id: str):
        """
        unlink task file
        """
        path = TASK_DIR / (pronto_id + EXT)
        if path.exists():
            path.unlink()

    @classmethod
    async def from_config(cls, pronto_id):
        """
        Loading from config
        """
        if (TASK_DIR / (pronto_id + EXT)).exists():
            with open(TASK_DIR / (pronto_id + EXT), "r", encoding="utf-8") as f:
                data = json.load(f)
                return cls(**data)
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
        (TASK_DIR / (self.pronto_id + EXT)).write_text(self.model_dump_json(indent=4), encoding="utf-8")
