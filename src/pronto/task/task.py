"""
Task class for operations and management
"""

import secrets
import string
import shutil
from contextlib import asynccontextmanager
from filelock import AsyncSoftFileLock
from typing import Any, Dict, List, Optional, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator
from fastmcp.types import Textarea
from ..storage import write_json
from ..custom_type import ProntoId, SectionId, SubSectionId, TaskId, TodoId
from settings import TASK_DIR, EXT

TodoStatus = Literal["pending", "in_progress", "completed"]
IdType = Literal["section", "subsection", "todo", "task"]

def _hide_internal_fields(schema: Dict[str, Any]) -> None:
    schema.get("properties", {}).pop("todo_key", None)
    schema.get("properties", {}).pop("section_key", None)
    schema.get("properties", {}).pop("subsection_key", None)

def _generate_unique_id(idtype: IdType = "todo") -> TaskId | TodoId | SectionId | SubSectionId:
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
    model_config = ConfigDict(json_schema_extra=_hide_internal_fields)
    todo_key: TodoId = Field(default_factory=lambda: _generate_unique_id("todo"))
    value: str = Field(..., description="Value of the todo")
    status: TodoStatus = Field(default="pending", description="Status of the todo")

class SubSection(BaseModel):
    """
    SubSection class for task subsections.
    """
    model_config = ConfigDict(json_schema_extra=_hide_internal_fields)
    subsection_key: SubSectionId = Field(default_factory=lambda: _generate_unique_id("subsection"))
    title: str = Field(..., description="Title of the subsection")
    content: Textarea = Field(..., description="Content of the subsection")

class Section(BaseModel):
    """
    Section class for task sections.
    """
    model_config = ConfigDict(json_schema_extra=_hide_internal_fields)
    section_key: SectionId = Field(default_factory=lambda: _generate_unique_id("section"))
    title: str = Field(..., description="Title of the section")
    content: Textarea = Field(..., description="Content of the section")
    subsections: Optional[List[SubSection]] = Field(default_factory=list, description="List of subsections in the section")

    @field_validator("subsections", mode="before")
    @classmethod
    def normalize_subsections(cls, value):
        return [] if value is None else value

    async def find_subsection_index(self, subsection_key: SubSectionId):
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

    @field_validator("sections", mode="before")
    @classmethod
    def normalize_sections(cls, value):
        return [] if value is None else value

    async def find_section_index(self, section_key: SectionId):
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
    pronto_id: ProntoId
    task_id: TaskId
    title: str
    description: str
    tags: Optional[List[str]] = Field(default_factory=list, description="List of tags for pronto")
    plan: Optional[Textarea] = Field(default=None, description="Plan for the task")
    todo: Optional[List[Todo]] = Field(default_factory=list, description="List of todos for the task")
    report: Optional[Report] = Field(default_factory=Report, description="Report for the task")

    @field_validator("todo", mode="before")
    @classmethod
    def normalize_todo(cls, value):
        return [] if value is None else value

    @field_validator("report", mode="before")
    @classmethod
    def normalize_report(cls, value):
        return Report() if value is None else value

    @staticmethod
    def _write_lock(pronto_id: ProntoId, task_id: TaskId):
        return AsyncSoftFileLock(TASK_DIR / f"{pronto_id}.{task_id}.lock")

    @classmethod
    @asynccontextmanager
    async def for_update(cls, pronto_id: ProntoId, task_id: TaskId):
        async with cls._write_lock(pronto_id, task_id):
            yield await cls.from_config(pronto_id, task_id)

    @classmethod
    async def init(
        cls,
        pronto_id: ProntoId,
        title: str,
        description: str,
        tags: Optional[List[str]] = None
    ):
        """
        init file
        """
        async with Task.workspace_lock(pronto_id):
            workspace = TASK_DIR / pronto_id
            if workspace.is_file() and workspace.stat().st_size == 0:
                # Earlier versions initialized workspaces with an empty marker file.
                workspace.unlink()
                workspace.mkdir()
            if not workspace.is_dir() and (TASK_DIR / (pronto_id + EXT)).is_file():
                workspace.mkdir()
            if not workspace.is_dir():
                return Error(message=f"Workspace {pronto_id} does not exist")

            while True:
                task = cls(
                    pronto_id=pronto_id,
                    task_id=_generate_unique_id(idtype="task"),
                    title=title,
                    description=description,
                    tags=tags or [],
                )
                try:
                    write_json(workspace / (task.task_id + EXT), task.model_dump_json(indent=4), create=True)
                except FileExistsError:
                    continue
                return task


    @classmethod
    async def unlink(
        cls,
        pronto_id: ProntoId,
        task_id: TaskId,
    ):
        """
        unlink task file
        """
        path = TASK_DIR / pronto_id / (task_id + EXT)
        async with cls._write_lock(pronto_id, task_id):
            path.unlink(missing_ok=True)

    @classmethod
    async def from_config(
        cls,
        pronto_id: ProntoId,
        task_id: TaskId,
    ):
        """
        Loading from config
        """
        path = TASK_DIR / pronto_id / (task_id + EXT)
        try:
            return cls.model_validate_json(path.read_bytes())
        except (FileNotFoundError, NotADirectoryError):
            return Error(message=f"Task {task_id} does not exist in workspace {pronto_id}")

    async def save(self):
        """
        Save the task to the corresponding JSON file.
        """
        write_json(TASK_DIR / self.pronto_id / (self.task_id + EXT), self.model_dump_json(indent=4))

class Task(BaseModel):
    pronto_id: ProntoId

    @staticmethod
    def workspace_lock(pronto_id: ProntoId):
        return AsyncSoftFileLock(TASK_DIR / f"{pronto_id}.lock")

    @classmethod
    async def list_tasks(cls, pronto_id: ProntoId):
        async with cls.workspace_lock(pronto_id):
            workspace = TASK_DIR / pronto_id
            if not workspace.is_dir():
                if workspace.is_file() or (TASK_DIR / (pronto_id + EXT)).is_file():
                    return {"status": "success", "tasks": []}
                return Error(message=f"Workspace {pronto_id} does not exist")
            tasks = []
            for path in sorted(workspace.glob(f"task_*{EXT}")):
                task = await TaskFile.from_config(pronto_id, path.stem)
                if isinstance(task, Error):
                    return task
                tasks.append({"task_id": task.task_id, "title": task.title, "tags": task.tags or []})
            return {"status": "success", "tasks": tasks}

    @classmethod
    async def init(
        cls,
        pronto_id: ProntoId,
    ):
        """
        init file
        """
        async with cls.workspace_lock(pronto_id):
            if (TASK_DIR / (pronto_id + EXT)).exists():
                raise FileExistsError(pronto_id)
            (TASK_DIR / pronto_id).mkdir()

    @classmethod
    async def unlink(cls, pronto_id: ProntoId):
        """
        unlink task file
        """
        async with cls.workspace_lock(pronto_id):
            path = TASK_DIR / pronto_id
            legacy_file = TASK_DIR / (pronto_id + EXT)
            if not path.exists() and not legacy_file.exists():
                return Error(message=f"Workspace {pronto_id} does not exist")
            if path.is_dir():
                for task_file in path.glob(f"task_*{EXT}"):
                    await TaskFile.unlink(pronto_id, task_file.stem)
                shutil.rmtree(path)
            else:
                path.unlink(missing_ok=True)
            legacy_file.unlink(missing_ok=True)
