"""Exercise the public MCP tools against an isolated filesystem."""

import asyncio
from concurrent.futures import ProcessPoolExecutor
import json
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastmcp import Client, FastMCP
from src.pronto import db_mcp, notes_mcp, register_init_and_unlink_pronto_tool, task_mcp


def insert_rows_from_worker(directory, pronto_id, count):
    """Run an independent MCP server using the same database directory."""
    async def insert_rows():
        server = FastMCP("worker")
        await db_mcp(server)
        async with Client(server) as client:
            ids = []
            for _ in range(count):
                result = await client.call_tool("add_db_table_row", {
                    "pronto_id": pronto_id, "table_name": "shared", "items": [],
                })
                ids.append(json.loads(result.content[0].text)["row"][0])
            return ids

    with patch("src.pronto.db.db.DB_DIR", directory):
        return asyncio.run(insert_rows())


def edit_workspace_from_worker(root, scope, task_id, worker_id):
    """Append to the same report and notes collection from independent MCP servers."""
    async def edit():
        server = FastMCP("writer")
        await task_mcp(server)
        await notes_mcp(server)
        async with Client(server) as client:
            for number in range(5):
                title = f"Worker {worker_id} entry {number}"
                entry = {"title": title, "content": "concurrency check"}
                report = await client.call_tool("edit_task_report", {
                    **scope, "task_id": task_id, "edit": {"op": "append", "section": entry},
                })
                note = await client.call_tool("add_note", {**scope, "note": entry})
                assert report.data["status"] == note.data["status"] == "success"

    with (
        patch("src.pronto.task.task.TASK_DIR", root / "TASK_DIR"),
        patch("src.pronto.notes.notes.NOTES_DIR", root / "NOTES_DIR"),
        patch("src.pronto.notes.notes.BM25_DIR", root / "BM25_DIR"),
    ):
        asyncio.run(edit())


class ProntoToolsTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        for module, variable in (
            ("task.task", "TASK_DIR"),
            ("db.db", "DB_DIR"),
            ("notes.notes", "NOTES_DIR"),
            ("notes.notes", "BM25_DIR"),
            ("notes.list", "BM25_DIR"),
        ):
            directory = self.root / variable
            directory.mkdir(exist_ok=True)
            self.enterContext(patch(f"src.pronto.{module}.{variable}", directory))

        server = FastMCP("test")
        for register in (register_init_and_unlink_pronto_tool, task_mcp, notes_mcp, db_mcp):
            await register(server)
        self.client = await self.enterAsyncContext(Client(server))
        self.called = set()
        self.workspace = {}
        self.workspace["pronto_id"] = (await self.call("init_pronto"))["pronto_id"]

    async def call(self, name, *, expected="success", **args):
        result = await self.client.call_tool(name, self.workspace | args)
        payload = json.loads(result.content[0].text)
        self.assertEqual(payload["status"], expected, (name, payload))
        self.called.add(name)
        return payload

    async def test_tool_workflows(self):
        await self.check_tasks()
        await self.check_notes()
        await self.check_database()
        await self.call("unlink_pronto")
        self.assertFalse(any(path.is_file() for path in self.root.rglob("*")))
        await self.call("unlink_pronto", expected="failed")
        names = {tool.name for tool in await self.client.list_tools()}
        self.assertEqual(len(names), 28)
        self.assertEqual({name for name in names if "report" in name},
                         {"get_task_report", "add_or_replace_task_report", "edit_task_report"})
        self.assertEqual(self.called, names)

    async def test_legacy_marker_and_null_sections(self):
        marker = self.root / "TASK_DIR" / self.workspace["pronto_id"]
        marker.rmdir()
        marker.touch()
        task = await self.call("create_new_task", title="Marker", description="")
        ref = {"task_id": task["task_id"]}
        await self.call("add_or_replace_task_report", **ref, report={"sections": None})
        await self.call("edit_task_report", **ref, edit={
            "op": "append", "section": {"title": "A", "content": "", "subsections": None},
        })
        self.assertTrue(marker.is_dir())

    async def test_search_short_notes_and_recover_after_index_error(self):
        note = {"title": "X", "content": ""}
        await self.call("add_note", note=note)
        with patch("src.pronto.notes.notes.BM25Search.index_save", side_effect=OSError("write failed")):
            await self.call("add_note", note={"title": "second", "content": "note"}, expected="failed")
        result = await self.call("list_or_search_notes", query="X")
        self.assertEqual([n["title"] for n in result["notes"]], ["X"])
        await self.call("update_note", note_key=result["notes"][0]["note_key"], title="!")
        self.assertEqual((await self.call("list_or_search_notes", query="X"))["notes"], [])

    async def test_search_returns_only_positive_matches(self):
        search = "list_or_search_notes"
        self.assertEqual((await self.call(search, query="roses"))["notes"], [])
        await self.call("add_note", note=[
            {"title": "Garden", "content": "Roses bloom"},
            {"title": "Telescope", "content": "Optics"},
        ])
        for query, titles in (("roses comet", ["Garden"]), ("comet", []), ("", []), ("!!!", [])):
            with self.subTest(query=query):
                result = await self.call(search, query=query)
                self.assertEqual([note["title"] for note in result["notes"]], titles)

    async def test_row_keys_survive_deletion_and_legacy_reload(self):
        ref = {"table_name": "inventory"}
        directory = self.root / "DB_DIR"
        path = directory / (self.workspace["pronto_id"] + ".json")
        await self.call("create_db_table", **ref)
        await self.call("add_db_table_column", **ref, column={"name": "count", "data_type": "integer"})
        await self.call("create_db_table", table_name="empty")

        # Simulate an old database whose highest surviving key is not the last row.
        legacy = json.loads(path.read_text())
        for table in legacy["tables"]:
            del table["next_pk"]
        legacy["tables"][0]["rows"] = [[9, 1], [2, 1]]
        path.write_text(json.dumps(legacy))

        await self.call("remove_db_table_row", **ref, column_name="pk", value=9)
        await self.call("add_db_table_row", **ref, items=[{"column_name": "count", "value": False}], expected="failed")
        row = await self.call("add_db_table_row", **ref, items=[{"column_name": "count", "value": 1}])
        self.assertEqual(row["row"][0], 10)
        await self.call("remove_db_table_row", **ref, column_name="count", value=1, all=True)
        self.assertEqual((await self.call("add_db_table_row", **ref, items=[]))["row"][0], 11)
        self.assertEqual((await self.call("add_db_table_row", table_name="empty", items=[]))["row"][0], 1)
        saved = json.loads(path.read_text())
        self.assertEqual([table["next_pk"] for table in saved["tables"]], [12, 2])

    async def test_concurrent_row_key_allocation(self):
        await self.call("create_db_table", table_name="shared")
        loop = asyncio.get_running_loop()
        with ProcessPoolExecutor(max_workers=3, mp_context=get_context("spawn")) as pool:
            batches = await asyncio.gather(*[
                loop.run_in_executor(pool, insert_rows_from_worker, self.root / "DB_DIR",
                                     self.workspace["pronto_id"], 10)
                for _ in range(3)
            ])
        self.assertEqual(sorted(pk for batch in batches for pk in batch), list(range(1, 31)))
        saved = await self.call("get_db_table_rows", table_name="shared", limit=50)
        self.assertEqual([row[0] for row in saved["rows"]], list(range(1, 31)))

    async def test_database_comparison_types(self):
        ref = {"table_name": "samples"}
        await self.call("create_db_table", **ref)
        await self.call("add_db_table_column", **ref, column={
            "name": "choice", "data_type": "enum", "enum_values": [True, 1, False, 0], "unique": True,
        })
        for value in (1, True, 0, False, None):
            await self.call("add_db_table_row", **ref, items=[{"column_name": "choice", "value": value}])

        summary = (await self.call("get_db_table_info", **ref))["enum_columns_summary"]
        self.assertEqual(json.dumps(summary["choice"]),
                         json.dumps([{"value": v, "count": 1} for v in (1, True, 0, False, None)]))

        async def filtered_pks(column, values, expected="success"):
            result = await self.call("get_db_table_rows", **ref, expected=expected,
                                     filters=[{"column_name": column, "values_in": values}])
            return [row[0] for row in result.get("rows", [])]

        for value, pk in ((1, 1), (True, 2), (0, 3), (False, 4), (None, 5)):
            with self.subTest(value=repr(value)):
                self.assertEqual(await filtered_pks("choice", value), [pk])
        self.assertEqual(await filtered_pks("pk", 42), [])
        self.assertEqual(await filtered_pks("choice", [False, True]), [2, 4])
        await filtered_pks("pk", [1, True], expected="failed")
        for bulk in (False, True):
            await self.call("remove_db_table_row", **ref, column_name="pk", value=True, all=bulk, expected="failed")
        self.assertEqual(len((await self.call("get_db_table_rows", **ref))["rows"]), 5)
        await self.call("remove_db_table_row", **ref, column_name="choice", value=True)
        await self.call("remove_db_table_row", **ref, column_name="choice", value=False, all=True)
        remaining = (await self.call("get_db_table_rows", **ref))["rows"]
        self.assertEqual([row[0] for row in remaining], [1, 3, 5])

    async def test_paged_rows(self):
        ref = {"table_name": "pages"}
        await self.call("create_db_table", **ref)
        await self.call("add_db_table_column", **ref, column={"name": "active", "data_type": "bool"})
        for pk in range(1, 110):
            await self.call("add_db_table_row", **ref, items=[{"column_name": "active", "value": bool(pk % 2)}])
        for head in (True, False):
            for filters in ([], [{"column_name": "active", "values_in": True}]):
                with self.subTest(head=head, filters=filters):
                    pages = []
                    cursor = None
                    while True:
                        page = await self.call("get_db_table_rows", **ref, head=head, filters=filters,
                                               limit=50, cursor=cursor)
                        self.assertLessEqual(len(page["rows"]), 50)
                        pages.append([row[0] for row in page["rows"]])
                        cursor = page["next_cursor"]
                        if cursor is None:
                            break
                        self.assertLess(len(pages), 4)
                    if not head:
                        pages.reverse()
                    self.assertEqual([pk for page in pages for pk in page],
                                     list(range(1, 110, 2 if filters else 1)))
        page = await self.call("get_db_table_rows", **ref, limit=1)
        await self.call("remove_db_table_row", **ref, column_name="pk", value=page["next_cursor"])
        await self.call("get_db_table_rows", **ref, cursor=page["next_cursor"], expected="failed")

    async def test_task_discovery_is_scoped_to_workspace(self):
        other = (await self.client.call_tool("init_pronto", {})).data["pronto_id"]
        await self.call("create_new_task", pronto_id=other, title="Private to other workspace", description="")
        for title in ("First task", "Second task"):
            await self.call("create_new_task", title=title, description="")
        tasks = (await self.call("list_tasks"))["tasks"]
        self.assertEqual(sorted(task["title"] for task in tasks), ["First task", "Second task"])
        for summary in tasks:
            self.assertEqual(set(summary), {"task_id", "title", "tags"})
            self.assertEqual((await self.call("get_task_todo", task_id=summary["task_id"]))["todo"], [])
        await self.call("unlink_pronto", pronto_id=other)
        await self.call("list_tasks", pronto_id=other, expected="failed")

    async def test_concurrent_task_and_note_edits(self):
        task_id = (await self.call("create_new_task", title="Shared", description=""))["task_id"]
        loop = asyncio.get_running_loop()
        with ProcessPoolExecutor(max_workers=3, mp_context=get_context("spawn")) as pool:
            await asyncio.gather(*[
                loop.run_in_executor(pool, edit_workspace_from_worker, self.root, self.workspace, task_id, worker)
                for worker in range(3)
            ])
        expected = sorted(f"Worker {worker} entry {n}" for worker in range(3) for n in range(5))
        report = await self.call("get_task_report", task_id=task_id)
        self.assertEqual(sorted(section["title"] for section in report["report"]["sections"]), expected)
        for params in ({}, {"query": "concurrency"}):
            results = await self.call("list_or_search_notes", limit=20, **params)
            self.assertEqual(sorted(note["title"] for note in results["notes"]), expected)

    async def test_workspace_collision_and_failed_initialization(self):
        existing = self.workspace["pronto_id"]
        fresh = "pronto_0042_aB1234"
        with patch("src.pronto.pronto._generate_unique_id", side_effect=[existing, fresh]):
            result = await self.client.call_tool("init_pronto", {})
        self.assertEqual(json.loads(result.content[0].text)["pronto_id"], fresh)
        with patch("src.pronto.pronto.NotesFile.init", side_effect=OSError("write failed")):
            result = await self.client.call_tool("init_pronto", {}, raise_on_error=False)
        self.assertTrue(result.is_error)
        self.assertEqual(len(list((self.root / "TASK_DIR").iterdir())), 2)
        self.assertEqual(len(list((self.root / "DB_DIR").iterdir())), 2)

    async def check_tasks(self):
        self.assertEqual((await self.call("list_tasks"))["tasks"], [])
        task = await self.call("create_new_task", title="First", description="Test", tags=["audit"])
        self.assertEqual((await self.call("list_tasks"))["tasks"], [
            {"task_id": task["task_id"], "title": "First", "tags": ["audit"]}])
        ref = {"task_id": task["task_id"]}
        await self.call("add_or_replace_task_plan", **ref, plan="Build")
        self.assertEqual((await self.call("get_task_plan", **ref))["plan"], "Build")
        todos = await self.call("add_or_replace_task_todo", **ref, todo=[{"value": "Run"}])
        await self.call("update_task_todo_status", **ref, todo_key=todos["todo"][0]["todo_key"], status="completed")
        self.assertEqual(len((await self.call("get_task_todo", **ref, filter={"status": "completed"}))["todo"]), 1)
        await self.call("add_or_replace_task_report", **ref, report={"title": "Draft"})
        async def edit(op, **fields):
            return await self.call("edit_task_report", **ref, edit={"op": op, **fields})

        await edit("update", conclusion="Done")
        self.assertEqual((await self.call("get_task_report", **ref))["report"]["title"], "Draft")
        content = {"title": "Results", "content": "Initial"}
        added = await edit("append", section=content)
        section = {"section_key": added["section"]["section_key"]}
        await edit("update", **section, title="Updated")
        self.assertEqual((await self.call("get_task_report", **ref, **section))["section"]["title"], "Updated")
        added = await edit("append", **section, subsection=content)
        key = added["subsection"]["subsection_key"]
        await edit("update", **section, subsection_key=key, content="Complete")
        sub = await self.call("get_task_report", **ref, **section, subsection_key=key)
        self.assertEqual(sub["subsection"]["content"], "Complete")
        self.assertEqual(sub["subsection"]["title"], "Results")
        missing = "subsection_ABC123" if key != "subsection_ABC123" else "subsection_DEF456"
        removed = await self.call("edit_task_report", **ref, expected="partial_success", edit={
            "op": "remove", **section, "subsection_key": [key, missing],
        })
        self.assertIn(missing, removed["message"])
        self.assertEqual(removed["section"]["subsections"], [])
        await edit("remove", section_key=[section["section_key"]])
        report = await self.call("get_task_report", **ref)
        self.assertEqual(report["report"]["sections"], [])

    async def test_invalid_report_targets_preserve_saved_report(self):
        task = await self.call("create_new_task", title="Checks", description="")
        ref = {"task_id": task["task_id"]}
        saved = await self.call("add_or_replace_task_report", **ref, report={
            "title": "Original", "sections": [{"title": "A", "content": "Unchanged"}],
        })
        section_key = saved["report"]["sections"][0]["section_key"]
        for invalid in (
            {"op": "append", "subsection": {"title": "Child", "content": ""}},
            {"op": "update", "subsection_key": "subsection_ABC123", "title": "Orphan"},
            {"op": "update", "section_key": section_key, "conclusion": "Wrong field"},
            {"op": "remove", "subsection_key": "subsection_ABC123"},
        ):
            result = await self.client.call_tool("edit_task_report", self.workspace | ref | {"edit": invalid},
                                                 raise_on_error=False)
            self.assertTrue(result.is_error, invalid)
        await self.call("get_task_report", **ref, subsection_key="subsection_ABC123", expected="failed")
        await self.call("edit_task_report", **ref, expected="failed", edit={
            "op": "update", "section_key": section_key, "subsection_key": "subsection_ABC123", "title": "Missing",
        })
        self.assertEqual((await self.call("get_task_report", **ref))["report"], saved["report"])

    async def check_notes(self):
        note = {"title": "Habitat", "content": "Wetland biodiversity"}
        added = await self.call("add_note", note=note)
        ref = {"note_key": added["notes_added"][0]["note_key"]}
        self.assertEqual((await self.call("get_note", **ref))["note"]["content"], note["content"])
        await self.call("update_note", **ref, content="Reed warblers")
        for args in ({}, {"query": "warblers"}):
            results = await self.call("list_or_search_notes", **args)
            self.assertEqual(results["notes"][0]["content"], "Reed warblers")
        await self.call("remove_note", **ref)
        await self.call("get_note", **ref, expected="failed")
        self.assertFalse((self.root / "BM25_DIR" / self.workspace["pronto_id"]).exists())
        await self.call("add_note", note=note)

    async def check_database(self):
        ref = {"table_name": "inventory"}
        await self.call("create_db_table", **ref)
        await self.call("create_db_table", **ref, expected="failed")
        self.assertEqual((await self.call("get_db_tables"))["tables"], ["inventory"])
        await self.call("add_db_table_column", **ref, column={"name": "count", "data_type": "integer"})
        await self.call("add_db_table_column", **ref, column={"name": "active", "data_type": "bool"})
        await self.call("update_db_table_column", **ref, column_name="count", update_column_name="units")
        for value in (1, 2, 2):
            await self.call("add_db_table_row", **ref, items=[
                {"column_name": "units", "value": value}, {"column_name": "active", "value": True}
            ])
        await self.call("add_db_table_row", **ref, items=[{"column_name": "units", "value": True}], expected="failed")
        info = await self.call("get_db_table_info", **ref)
        self.assertEqual(info["total_no_of_rows"], 3)
        await self.call("update_db_table_column", **ref, column_name="units", update_unique=True, expected="failed")
        await self.call("update_db_table_row", **ref, primary_key_column_row_value=1, items=[{"column_name": "units", "value": 4}])
        rows = await self.call("get_db_table_rows", **ref, filters=[{"column_name": "units", "values_in": 4}])
        self.assertEqual(rows["rows"], [[1, 4, True]])
        await self.call("remove_db_table_column", **ref, column_name="active")
        await self.call("remove_db_table_row", **ref, column_name="units", value=2, all=True)
        self.assertEqual((await self.call("get_db_table_rows", **ref))["rows"], [[1, 4]])
        await self.call("delete_db_table", **ref)
        self.assertEqual((await self.call("get_db_tables"))["tables"], [])


if __name__ == "__main__":
    unittest.main()
