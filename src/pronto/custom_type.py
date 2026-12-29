"""
Custom Variable Type
"""

from typing import Annotated
from pydantic import Field

type ProntoId = Annotated[str, Field(pattern=r"^pronto_[0-9]{4}_[A-Za-z0-9]{6}$")]
type TaskId = Annotated[str, Field(pattern=r"^task_[A-Za-z0-9]{6}$")]
type TodoId = Annotated[str, Field(pattern=r"^todo_[A-Za-z0-9]{6}$")]
type SectionId = Annotated[str, Field(pattern=r"^section_[A-Za-z0-9]{6}$")]
type SubSectionId = Annotated[str, Field(pattern=r"^subsection_[A-Za-z0-9]{6}$")]
type NoteId = Annotated[str, Field(pattern=r"^note_[A-Za-z0-9]{6}$")]
type TableId = Annotated[str, Field(pattern=r"^table_[A-Za-z0-9]{6}$")]
