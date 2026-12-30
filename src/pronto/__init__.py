"""
main runner
"""

import asyncio
from fastmcp import FastMCP
from .pronto import register_init_and_unlink_pronto_tool
from .task import task_mcp
from .notes import notes_mcp
from .db import db_mcp

WORKSPACE_INSTRUCTIONS = """Use init_pronto to create a workspace, or reuse an existing pronto_id to continue work.
Tasks, notes, and database tables share that workspace and can be used independently.

For task tracking, create a task with create_new_task or find its task_id with list_tasks.
Use the task_id together with its pronto_id.
Set a plan, track todos, or write a report as needed. The add_or_replace tools replace the
whole plan, todo list, or report respectively. Use get_task_report for the full report or
supply section and subsection keys for a targeted read. Use edit_task_report to append,
update, or remove report entries. Keep the keys returned for subsequent calls.

For searchable notes, call add_note and keep the returned note_key for reads and edits.
Use list_or_search_notes to browse notes, find keys by title, or search their text.

For structured records, call create_db_table, add columns, then insert rows. Use table_name
to address the table. Keep each row's integer pk for later updates or removal.
Use get_db_table_info to interpret row values in column order. Read or filter pages with
get_db_table_rows. Supply next_cursor as cursor to continue until next_cursor is null.

Check the status field after each call. For partial_success, inspect message for missing
keys before retrying. Use unlink_pronto only to permanently delete the entire workspace."""


async def _run() -> None:
    """
    Async server setup and runner
    """
    mcp = FastMCP("pronto", instructions=WORKSPACE_INSTRUCTIONS)
    await register_init_and_unlink_pronto_tool(mcp)
    await task_mcp(mcp)
    await notes_mcp(mcp)
    await db_mcp(mcp)
    await mcp.run_async(transport="http", host="0.0.0.0", port=2343)


def main() -> None:
    """
    Synchronous entry point for [project.scripts]
    """
    asyncio.run(_run())


if __name__ == "__main__":
    main()
