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
        self.assertEqual(self.called, {tool.name for tool in await self.client.list_tools()})

    async def test_legacy_marker_and_null_sections(self):
        marker = self.root / "TASK_DIR" / self.workspace["pronto_id"]
        marker.rmdir()
        marker.touch()
        task = await self.call("create_new_task", title="Marker", description="")
        ref = {"task_id": task["task_id"]}
        await self.call("add_or_replace_task_report", **ref, report={"sections": None})
        await self.call("add_task_report_section", **ref, section={"title": "A", "content": "", "subsections": None})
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

        async def filtered_pks(column, values, expected="success"):
            result = await self.call("get_db_table_rows_with_filter", **ref, expected=expected,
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
        task = await self.call("create_new_task", title="First", description="Test")
        ref = {"task_id": task["task_id"]}
        await self.call("add_or_replace_task_plan", **ref, plan="Build")
        self.assertEqual((await self.call("get_task_plan", **ref))["plan"], "Build")
        todos = await self.call("add_or_replace_task_todo", **ref, todo=[{"value": "Run"}])
        await self.call("update_task_todo_status", **ref, todo_key=todos["todo"][0]["todo_key"], status="completed")
        self.assertEqual(len((await self.call("get_task_todo", **ref, filter={"status": "completed"}))["todo"]), 1)
        await self.call("add_or_replace_task_report", **ref, report={"title": "Draft"})
        await self.call("update_task_report", **ref, conclusion="Done")
        self.assertEqual((await self.call("get_task_report", **ref))["report"]["title"], "Draft")
        section = {"title": "Results", "content": "Initial"}
        report = await self.call("add_task_report_section", **ref, section=section)
        ref["section_key"] = report["report"]["sections"][0]["section_key"]
        await self.call("update_task_report_section", **ref, title="Updated")
        self.assertEqual((await self.call("get_task_report_section", **ref))["section"]["title"], "Updated")
        result = await self.call("add_task_report_section_subsection", **ref, subsection=section)
        key = result["section"]["subsections"][0]["subsection_key"]
        await self.call("update_task_report_section_subsection", **ref, subsection_key=key, content="Complete")
        sub = await self.call("get_task_report_section_subsection", **ref, subsection_key=key)
        self.assertEqual(sub["subsection"]["content"], "Complete")
        await self.call("remove_task_report_section_subsection", **ref, subsection_key=[key])
        await self.call("remove_task_report_section", **ref)
        report = await self.call("get_task_report", task_id=ref["task_id"])
        self.assertEqual(report["report"]["sections"], [])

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
        rows = await self.call("get_db_table_rows_with_filter", **ref, filters=[{"column_name": "units", "values_in": 4}])
        self.assertEqual(rows["rows"], [[1, 4, True]])
        await self.call("remove_db_table_column", **ref, column_name="active")
        await self.call("remove_db_table_row", **ref, column_name="units", value=2, all=True)
        self.assertEqual((await self.call("get_db_table_rows", **ref))["rows"], [[1, 4]])
        await self.call("delete_db_table", **ref)
        self.assertEqual((await self.call("get_db_tables"))["tables"], [])


if __name__ == "__main__":
    unittest.main()
