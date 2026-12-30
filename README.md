# Pronto

Pronto is a Python MCP server that gives an MCP client a persistent workspace for task plans, todos, reports, searchable notes, and structured tables. Each workspace has a `pronto_id`. Keep that ID to resume work across client sessions.

## Run the server

From the repository root, use Python 3.14 and uv:

```sh
uv sync --locked
uv run pronto
```

Connect your MCP client using **Streamable HTTP** at `http://127.0.0.1:2343/mcp`. The server listens on `0.0.0.0:2343` and configures no application-level authentication. On connection, the client receives workspace instructions and can discover all 28 tools with their inputs.

## Workspace workflow

Call `init_pronto` once for a new workspace. To continue an existing one, pass its saved `pronto_id` directly to the tools you need. Tasks, notes, and tables can be used independently or together.

| Area | Tools | Typical workflow |
| --- | ---: | --- |
| Workspace | 2 | `init_pronto` creates a workspace. `unlink_pronto` permanently deletes its tasks, notes, search index, and tables. |
| Tasks | 10 | Call `create_new_task` or use `list_tasks` to recover a task ID by title and tags. Use it with `pronto_id` to manage the plan, todos, and report. The saved todos, sections, and subsections carry keys for targeted edits. |
| Notes | 5 | Call `add_note` with a title and content. Use `list_or_search_notes` to browse or search, and use the returned `note_key` to read, edit, or delete a note. |
| Database | 11 | Call `create_db_table`, add typed columns, then insert rows. Address the table by `table_name`. Keep the generated integer `pk` to update or remove a particular row. |

### Work with a task report

All three report tools take the same `pronto_id` and `task_id`.

| Tool | When to use it |
| --- | --- |
| `get_task_report` | Read the full report. Add `section_key` to read a section, or both `section_key` and `subsection_key` to read one subsection. |
| `add_or_replace_task_report` | Save a complete draft in one call. This replaces the previous report, including its sections. |
| `edit_task_report` | Send one `edit` object to append, update, or remove an entry. Appends and updates return the affected entry. Removal returns the parent and accepts a list of child keys for bulk deletion. |

For example, append a section with this `edit` object:

```json
{"op": "append", "section": {"title": "Stock count", "content": "Count in progress."}}
```

Use the returned `section.section_key` in the next edit. To update that section's text, substitute its key in this example:

```json
{"op": "update", "section_key": "section_aB1234", "content": "Counted 12 notebooks."}
```

Callers using the older section and subsection tools can pass their existing keys to `get_task_report` for reads or `edit_task_report` for writes. To change report-level fields, send `op` set to `update` and the new title, description, or conclusion.

### Track a stock count

With the server running, run this Python example in the project environment. It creates a workspace, records an observation, and stores the count as an integer row. It prints the identifiers you can use to continue the task.

```python
import asyncio
from fastmcp import Client


async def main():
    async with Client("http://127.0.0.1:2343/mcp") as client:
        async def call(tool, **arguments):
            result = await client.call_tool(tool, arguments)
            payload = result.data
            if payload["status"] != "success":
                raise RuntimeError(payload["message"])
            return payload

        workspace = await call("init_pronto")
        scope = {"pronto_id": workspace["pronto_id"]}
        print("Workspace:", scope["pronto_id"])

        task = await call("create_new_task", **scope,
                          title="Stock count", description="Count items on shelf A.")
        await call("add_or_replace_task_plan", **scope, task_id=task["task_id"],
                   plan="Count the shelf, record the result, then check discrepancies.")
        print("Task:", task["task_id"])

        notes = await call("add_note", **scope,
                           note={"title": "Shelf A", "content": "Counted 12 notebooks."})
        print("Note:", notes["notes_added"][0]["note_key"])

        table = {**scope, "table_name": "stock"}
        await call("create_db_table", **table)
        await call("add_db_table_column", **table,
                   column={"name": "quantity", "data_type": "integer"})
        result = await call("add_db_table_row", **table,
                            items=[{"column_name": "quantity", "value": 12}])
        print("Row:", result["row"])  # [1, 12] in this new table


asyncio.run(main())
```

## Tool behavior worth knowing

- **Task replacements and batch edits.** The `add_or_replace` tools replace the entire plan, todo list, or report. Sending an empty todo list clears it. When a batch status update or section removal reports `partial_success`, matching items have already been updated. Check `message` for missing keys before retrying.
- **Note search.** Pass `query` to `list_or_search_notes` for BM25 keyword search across titles and content. Matches appear in `notes`, ranked by relevance. A search with no matches returns an empty list. Use `only_titles=true` for a key-and-title listing under `data`.
- **Table summaries.** `get_db_table_info` returns column order, types, and enum counts. Each enum column has an array of records such as `[{"value": 1, "count": 2}, {"value": true, "count": 1}]`. Clients reading the former value-to-count object should now use each record's `value` and `count`.
- **Table rows.** Use `get_db_table_rows` for both browsing and filtering. Callers of the former `get_db_table_rows_with_filter` can use the same `filters` argument here. Each row is an array in column order. Every filter must match, and values are compared by both type and value.
- **Pagination.** Pages default to 20 rows and allow up to 50. Start with no `cursor`. Pass the returned `next_cursor` as `cursor` with the same workspace, table, filters, and direction until it is null. Set `head=false` to page backwards from the end. Each page keeps its rows in stored order. Pages read current data. If the cursor row is deleted between calls, restart from the first page.

## Storage and tests

The default data directory is `media/` beside `settings.py`. Tasks, notes, and database records are stored as JSON, with BM25 search indexes under `media/bm25/`. To choose another data root, set `dirs.media` in [settings.toml](settings.toml) to an absolute writable path. Pronto reads `settings.toml` from the working directory when present and otherwise uses the copy beside `settings.py`.

Task edits hold a per-task file lock. Note edits and searches share a per-workspace notes lock so the notes file and its BM25 index are accessed together. Database writes use a separate per-workspace lock. Each table persists its next integer primary key, so deleting rows preserves the allocation counter.

Run the integration tests from the repository root. They use temporary storage and exercise the tools through FastMCP.

```sh
uv run python -m unittest -q
```
