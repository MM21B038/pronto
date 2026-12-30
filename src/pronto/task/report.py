"""Read, replace, and edit a task report."""

from typing import Annotated, Literal
from fastmcp import FastMCP
from fastmcp.types import Textarea
from pydantic import BaseModel, ConfigDict, Discriminator, Tag
from ..custom_type import ProntoId, SectionId, SubSectionId, TaskId
from .task import Error, Report, Section, SubSection, TaskFile


class EditInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AppendSection(EditInput):
    op: Literal["append"]
    section: Section


class AppendSubsection(EditInput):
    op: Literal["append"]
    section_key: SectionId
    subsection: SubSection


class UpdateReport(EditInput):
    op: Literal["update"]
    title: str | None = None
    description: Textarea | None = None
    conclusion: Textarea | None = None


class UpdateSection(EditInput):
    op: Literal["update"]
    section_key: SectionId
    title: str | None = None
    content: Textarea | None = None


class UpdateSubsection(UpdateSection):
    subsection_key: SubSectionId


class RemoveSections(EditInput):
    op: Literal["remove"]
    section_key: SectionId | list[SectionId]


class RemoveSubsections(EditInput):
    op: Literal["remove"]
    section_key: SectionId
    subsection_key: SubSectionId | list[SubSectionId]


def _operation(edit):
    return edit.get("op") if isinstance(edit, dict) else getattr(edit, "op", None)


type ReportEdit = Annotated[
    Annotated[AppendSection | AppendSubsection, Tag("append")]
    | Annotated[UpdateReport | UpdateSection | UpdateSubsection, Tag("update")]
    | Annotated[RemoveSections | RemoveSubsections, Tag("remove")],
    Discriminator(_operation),
]


async def _find_target(
    report: Report, section_key: SectionId | None = None, subsection_key: SubSectionId | None = None,
) -> Report | Section | SubSection | Error:
    if section_key is None:
        if subsection_key is not None:
            return Error(message="A subsection_key requires its parent section_key")
        return report
    index = await report.find_section_index(section_key)
    if isinstance(index, Error):
        return index
    section = report.sections[index]
    if subsection_key is None:
        return section
    index = await section.find_subsection_index(subsection_key)
    if isinstance(index, Error):
        return index
    return section.subsections[index]


def _result(target: Report | Section | SubSection):
    if isinstance(target, Report):
        return {"status": "success", "report": target}
    if isinstance(target, Section):
        return {"status": "success", "section": target}
    return {"status": "success", "subsection": target}


async def _remove(report: Report, edit: RemoveSections | RemoveSubsections):
    if isinstance(edit, RemoveSections):
        parent = report
        keys = edit.section_key
        entries, find_index = report.sections, report.find_section_index
    else:
        parent = await _find_target(report, edit.section_key)
        if isinstance(parent, Error):
            return parent
        keys = edit.subsection_key
        entries, find_index = parent.subsections, parent.find_subsection_index

    missing = []
    if isinstance(keys, str):
        keys = [keys]
    for key in keys:
        index = await find_index(key)
        if isinstance(index, Error):
            missing.append(key)
        else:
            entries.pop(index)
    result = _result(parent)
    if missing:
        result.update(status="partial_success", message=f"Missing keys: {', '.join(missing)}")
    return result


async def _apply_edit(report: Report, edit: ReportEdit):
    if isinstance(edit, AppendSection):
        report.sections.append(edit.section)
        return _result(edit.section)
    if isinstance(edit, AppendSubsection):
        section = await _find_target(report, edit.section_key)
        if isinstance(section, Error):
            return section
        section.subsections.append(edit.subsection)
        return _result(edit.subsection)
    if isinstance(edit, (RemoveSections, RemoveSubsections)):
        return await _remove(report, edit)

    section_key = edit.section_key if isinstance(edit, UpdateSection) else None
    subsection_key = edit.subsection_key if isinstance(edit, UpdateSubsection) else None
    target = await _find_target(report, section_key, subsection_key)
    if isinstance(target, Error):
        return target
    changes = edit.model_dump(exclude={"op", "section_key", "subsection_key"}, exclude_none=True)
    if not changes:
        return Error(message="Supply at least one field to update")
    for field, value in changes.items():
        setattr(target, field, value)
    return _result(target)


async def register_report_tools(mcp: FastMCP) -> None:
    @mcp.tool()
    async def get_task_report(
        pronto_id: ProntoId, task_id: TaskId,
        section_key: SectionId | None = None, subsection_key: SubSectionId | None = None,
    ):
        """Read the whole report, one section by section_key, or one subsection by both keys.
        The response contains the selected report, section, or subsection under that field name.
        """
        task = await TaskFile.from_config(pronto_id, task_id)
        if isinstance(task, Error):
            return task
        target = await _find_target(task.report, section_key, subsection_key)
        if isinstance(target, Error):
            return target
        return _result(target)

    @mcp.tool()
    async def add_or_replace_task_report(pronto_id: ProntoId, task_id: TaskId, report: Report):
        """Save a complete report, replacing all previous sections and subsections.
        Returns the saved report with its keys. Use edit_task_report for a targeted change.
        """
        async with TaskFile.for_update(pronto_id, task_id) as task:
            if isinstance(task, Error):
                return task
            task.report = report
            await task.save()
            return {"status": "success", "message": "Task report added successfully", "report": report}

    @mcp.tool()
    async def edit_task_report(pronto_id: ProntoId, task_id: TaskId, edit: ReportEdit):
        """Apply one edit to a report. Set edit.op to append, update, or remove.

        Append a section, or supply section_key and a subsection to append beneath it.
        Update report title, description, or conclusion without keys. For a section or
        subsection, supply its keys and the title or content to change. Appends and updates
        return the affected report, section, or subsection with its keys.

        Remove sections by section_key (one key or a list). To remove subsections, supply
        their parent section_key and one subsection_key or a list. Removal returns the
        parent. Missing child keys yield partial_success and matching entries are removed.
        """
        async with TaskFile.for_update(pronto_id, task_id) as task:
            if isinstance(task, Error):
                return task
            result = await _apply_edit(task.report, edit)
            if isinstance(result, Error):
                return result
            await task.save()
            return result
