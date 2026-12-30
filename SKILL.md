---
name: pronto
description: Use the Pronto MCP server to resume a persistent workspace, track tasks and reports, search notes, and query or update structured tables. Apply when a user asks to work in Pronto or supplies a Pronto workspace ID.
---

# Use a Pronto workspace

Use the connected Pronto MCP tools. The default local endpoint is `http://127.0.0.1:2343/mcp` over Streamable HTTP. Tool names below are the server names. Use the names and argument schemas advertised by the connected client if it adds a namespace.

## Choose the scope before writing

- **Resume existing work.** Reuse the supplied or previously returned `pronto_id`. If a task ID is missing, call `list_tasks` in that workspace and match its title and tags. If the workspace ID itself is missing, look for it in the conversation or handoff. Ask for it if necessary. Pronto has no workspace-listing tool.
- **Start fresh.** Call `init_pronto` with `{}` when a new workspace is intended. Each successful call creates a separate workspace. Keep its returned ID for every subsequent call.
- **Choose the smallest useful operation.** Use a task for work that needs a plan, progress, or report. Use a note for searchable prose. Use a table for typed records and filters. Notes and tables need only workspace scope and can be used without creating a task.
- **Keep returned identifiers.** Use actual keys from results. A task belongs to one workspace, a subsection belongs to one section, and a row key belongs to one table. Include the workspace ID and relevant task ID, note key, or table name in a handoff so another agent can resume.

## Track tasks and edit reports

Use `create_new_task` with a title and description when a distinct task is needed. Pass both `pronto_id` and `task_id` to its plan, todo, and report tools.

| Intent | Tool and handling |
| --- | --- |
| Read or revise a plan | `get_task_plan` returns the current text or null. `add_or_replace_task_plan` takes the complete plan. Read it first when revising an existing passage. |
| Set a checklist | `add_or_replace_task_todo` replaces the entire list. Supply each item's `value` and optional `status`. New items default to `pending`. An empty list clears the checklist. Capture the returned `todo_key` values. |
| Record progress | `get_task_todo` accepts a filter such as `{"status":"in_progress"}`. Pass one key or a list of keys to `update_task_todo_status` when setting the same status. Allowed statuses are `pending`, `in_progress`, and `completed`. |
| Read a report | `get_task_report` reads the full document. Pass `section_key` to read one section, or both `section_key` and `subsection_key` for a single subsection. |
| Save a complete report | `add_or_replace_task_report` replaces the report and its entire section tree. Use this for a complete draft or an explicitly requested replacement. |
| Change part of a report | `edit_task_report` takes one `edit` object. Append, update, or remove the requested entry. A targeted edit preserves sibling entries. |

For example, to add a finding and later revise its wording, send this `edit` object with the task and workspace IDs:

```json
{"op":"append","section":{"title":"Findings","content":"Counted 12 notebooks."}}
```

Read `section.section_key` from the response. In the next call, set `op` to `update`, pass that key as `section_key`, and supply only the new `content`. To append a child, pass the parent key and a `subsection` object containing `title` and `content`. To edit the report's own title, description, or conclusion, omit both keys. For `remove`, use a section key or list of section keys, or a parent section key plus one or more subsection keys. Removing a section also removes its children.

## Store and find notes

Use `add_note` with a single `note` or a list of notes, each with `title` and `content`. Batch related new notes in one call to save and index them together. The response field `notes_added` contains their keys.

Choose a mode of `list_or_search_notes` based on what you know:

- **Known title or missing key:** `only_titles=true` returns all titles and keys in `data` and takes precedence over search and paging.
- **Known words in the note:** pass a compact keyword `query` and a useful `limit`. Search ranks positive BM25 matches across titles and content in `notes`. An empty result means no lexical match for that query. Try a distinctive term or browse titles if the note is still needed.
- **Browse in pages:** omit the query and use `page_no` starting at 1, with `limit` defaulting to 10. Use `total_pages` to stop. An empty workspace reports `failed` for browsing or titles and an empty `notes` list for search.

Use `get_note` for a known key, `update_note` for selected title or content changes, and `remove_note` to delete that note.

## Work with tables

Discover existing tables with `get_db_tables`. Use `get_db_table_info` for column names, types, order, row count, null counts, and typed enum counts. For a new table, call `create_db_table` with `table_name`, then `add_db_table_column` for each needed column. Types are `string`, `integer`, `bool`, and `enum`. Supply `enum_values` for an enum. When adding a column to populated rows, its default or `exist_row_value` must satisfy its constraints.

- **Insert or update:** `add_db_table_row` takes `items` such as `[{"column_name":"quantity","value":12}]`. Omitted columns use their defaults. Keep the generated integer `pk` at the start of the returned `row`. For `update_db_table_row`, pass that row's primary key as `primary_key_column_row_value` and supply only the cells being changed.
- **Query:** use `get_db_table_rows` for both browsing and filtering. A filter such as `{"column_name":"quantity","values_in":[10,12]}` matches either value. Wrap filters in the `filters` list. Every filter must match. Preserve JSON types, including the distinction between integer `1`, boolean `true`, and string `"1"`. Interpret positional rows using the column order from the table definition.
- **Page:** start without `cursor`. If more rows are needed, pass the returned `next_cursor` as `cursor` with the same table, filters, and `head` direction. Stop at null. Pages default to 20 and are capped at 50. With `head=false`, pages traverse from the end while rows inside each page retain stored order. A deleted cursor row requires restarting the query. If producing an exhaustive result across a restart, reconcile rows by `pk`.
- **Change schema or delete:** `update_db_table_column` validates its changes against existing rows. `remove_db_table_column` deletes the column's values from every row. To delete one known row with `remove_db_table_row`, use `column_name` set to `pk` and the integer key as `value`. The default removes the first match. Set `all=true` only for an intended bulk deletion. `delete_db_table` removes the table and all of its rows.

## Handle results and resume safely

Inspect the returned `status` even when the MCP call completes. On `success`, use the returned saved object or keys directly. On `failed`, read `message` and resolve the specific scope, key, or value error. A schema validation error can arrive as an MCP tool error before the operation runs.

On `partial_success`, matching items have already been changed. Read the missing keys in `message` and reconcile only the outstanding items. After a timeout or dropped response to a create or append, inspect the relevant task, report, note list, or rows before retrying. Repeating the same write can create duplicates. If the outcome cannot be determined, report the uncertainty.

Leave the workspace available for follow-up. Use `unlink_pronto` only when the requested action is to permanently delete that workspace and all its contents.
