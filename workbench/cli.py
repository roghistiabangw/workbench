from __future__ import annotations

import argparse
import json
from pathlib import Path

from .models import (
    Note,
    Task,
    Snippet,
    ProjectChecklist,
    ChecklistItem,
    WorkbenchState,
)
from .storage import load_state, save_state
from .services import (
    self_check,
    weekly_report,
    daily_review,
    search_all,
    tag_summary,
    collect_tags,
    checklist_progress,
    set_checklist_item_done,
    list_checklist_items,
    add_checklist_item,
    list_checklists,
    create_checklist,
    export_snippets,
    search_snippets,
    list_snippets,
    create_snippet,
    task_summary_counts,
    filter_tasks,
    update_task_status,
    get_task,
    list_tasks,
    create_task,
    restore_note,
    archive_note,
    update_note,
    get_note,
    list_notes,
    create_note,
)


def demo_state() -> WorkbenchState:
    return WorkbenchState(
        notes=[
            Note(
                id="note-demo",
                title="First note",
                body="Capture useful project thoughts here.",
                tags=["demo", "notes"],
            )
        ],
        tasks=[
            Task(
                id="task-demo",
                title="Review the workbench plan",
                priority="high",
                tags=["demo", "planning"],
            )
        ],
        snippets=[
            Snippet(
                id="snippet-1",
                title="Python hello",
                language="python",
                body="print('Hello, World!')",
                tags=["hello", "demo"],
            )
        ],
        checklists=[
            ProjectChecklist(
                id="cl-demo",
                name="Demo checklist",
                description="Sample items for the demo state.",
                status="active",
                items=[
                    ChecklistItem(id="ci-1", text="Clone repo", done=False),
                    ChecklistItem(id="ci-2", text="Install deps", done=True),
                ],
            )
        ],
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="workbench", description="Workbench: local notes, tasks, snippets, and checklists.")
    parser.add_argument("--data", type=Path, default=Path("workbench.json"))
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("demo")
    subparsers.add_parser("summary")
    demo_print = subparsers.add_parser("demo-print")
    demo_print.set_defaults(_print_demo=True)

    notes_cmd = subparsers.add_parser("notes")
    tasks_cmd = subparsers.add_parser("tasks")
    snippets_cmd = subparsers.add_parser("snippets")
    checklists_cmd = subparsers.add_parser("checklists")

    note_add = subparsers.add_parser("note-add")
    note_add.add_argument("--title", required=True)
    note_add.add_argument("--body", default="")
    note_add.add_argument("--tag", action="append", default=[])
    subparsers.add_parser("note-list")

    note_show = subparsers.add_parser("note-show")
    note_show.add_argument("note_id")
    note_update = subparsers.add_parser("note-update")
    note_update.add_argument("note_id")
    note_update.add_argument("--title")
    note_update.add_argument("--body")
    note_update.add_argument("--tag", action="append")

    note_archive = subparsers.add_parser("note-archive")
    note_archive.add_argument("note_id")
    note_restore = subparsers.add_parser("note-restore")
    note_restore.add_argument("note_id")

    task_add = subparsers.add_parser("task-add")
    task_add.add_argument("--title", required=True)
    task_add.add_argument("--priority", default="normal")
    task_add.add_argument("--owner", default="")
    task_add.add_argument("--due-date", default="")
    task_add.add_argument("--tag", action="append", default=[])
    task_list = subparsers.add_parser("task-list")
    task_list.add_argument("--status")
    task_list.add_argument("--owner")
    task_list.add_argument("--priority")
    task_list.add_argument("--tag")
    task_list.add_argument("--due-from")
    task_list.add_argument("--due-to")

    task_status = subparsers.add_parser("task-status")
    task_status.add_argument("task_id")
    task_status.add_argument("status")

    subparsers.add_parser("task-summary")

    snippet_add = subparsers.add_parser("snippet-add")
    snippet_add.add_argument("--title", required=True)
    snippet_add.add_argument("--language", required=True)
    snippet_add.add_argument("--body", default="")
    snippet_add.add_argument("--tag", action="append", default=[])
    snippet_add.add_argument("--source", default="")
    subparsers.add_parser("snippet-list")

    snippet_search = subparsers.add_parser("snippet-search")
    snippet_search.add_argument("--query", required=True)

    subparsers.add_parser("snippet-export")

    checklist_add = subparsers.add_parser("checklist-add")
    checklist_add.add_argument("--name", required=True)
    checklist_add.add_argument("--description", default="")
    subparsers.add_parser("checklist-list")

    checklist_item_add = subparsers.add_parser("checklist-item-add")
    checklist_item_add.add_argument("--checklist", required=True)
    checklist_item_add.add_argument("--text", required=True)
    checklist_items = subparsers.add_parser("checklist-items")
    checklist_items.add_argument("--checklist", required=True)

    checklist_item_done = subparsers.add_parser("checklist-item-done")
    checklist_item_done.add_argument("--checklist", required=True)
    checklist_item_done.add_argument("--item", required=True)
    checklist_item_done.add_argument("--undone", action="store_true")
    checklist_progress_cmd = subparsers.add_parser("checklist-progress")
    checklist_progress_cmd.add_argument("--checklist", required=True)

    subparsers.add_parser("tag-list")

    search_cmd = subparsers.add_parser("search")
    search_cmd.add_argument("--query", required=True)

    subparsers.add_parser("review")

    subparsers.add_parser("weekly-report")

    subparsers.add_parser("self-check")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if getattr(args, "_print_demo", False):
        state = demo_state()
        print(json.dumps(state_to_dict(state), ensure_ascii=False, indent=2))
        return 0

    if args.command == "demo":
        save_state(args.data, demo_state())
        print(f"Demo state saved to {args.data}")
        return 0
    if args.command == "summary":
        state = load_state(args.data)
        print(
            f"notes={len(state.notes)} tasks={len(state.tasks)} "
            f"snippets={len(state.snippets)} checklists={len(state.checklists)}"
        )
        return 0

    if args.command == "notes":
        state = load_state(args.data)
        print(f"notes={len(state.notes)}")
        return 0
    if args.command == "tasks":
        state = load_state(args.data)
        print(f"tasks={len(state.tasks)}")
        return 0
    if args.command == "snippets":
        state = load_state(args.data)
        print(f"snippets={len(state.snippets)}")
        return 0
    if args.command == "checklists":
        state = load_state(args.data)
        print(f"checklists={len(state.checklists)}")
        return 0


    if args.command == "note-add":
        state = load_state(args.data)
        note = create_note(state, args.title, args.body, args.tag)
        save_state(args.data, state)
        print(note.id)
        return 0
    if args.command == "note-list":
        state = load_state(args.data)
        for note in list_notes(state):
            print(f"{note.id} {note.title}")
        return 0


    if args.command == "note-show":
        state = load_state(args.data)
        note = get_note(state, args.note_id)
        print(f"{note.id} {note.title}\n{note.body}")
        return 0
    if args.command == "note-update":
        state = load_state(args.data)
        note = update_note(state, args.note_id, args.title, args.body, args.tag)
        save_state(args.data, state)
        print(note.id)
        return 0


    if args.command == "note-archive":
        state = load_state(args.data)
        archive_note(state, args.note_id)
        save_state(args.data, state)
        print(args.note_id)
        return 0
    if args.command == "note-restore":
        state = load_state(args.data)
        restore_note(state, args.note_id)
        save_state(args.data, state)
        print(args.note_id)
        return 0


    if args.command == "task-add":
        state = load_state(args.data)
        task = create_task(state, args.title, args.priority, args.owner, args.due_date, args.tag)
        save_state(args.data, state)
        print(task.id)
        return 0
    if args.command == "task-list":
        state = load_state(args.data)
        for task in filter_tasks(state, args.status, args.owner, args.priority, args.tag, args.due_from, args.due_to):
            print(f"{task.id} {task.status} {task.title}")
        return 0


    if args.command == "task-status":
        state = load_state(args.data)
        task = update_task_status(state, args.task_id, args.status)
        save_state(args.data, state)
        print(f"{task.id} {task.status}")
        return 0


    if args.command == "task-summary":
        state = load_state(args.data)
        print(json.dumps(task_summary_counts(state), ensure_ascii=False, sort_keys=True))
        return 0


    if args.command == "snippet-add":
        state = load_state(args.data)
        snippet = create_snippet(state, args.title, args.language, args.body, args.tag, args.source)
        save_state(args.data, state)
        print(snippet.id)
        return 0
    if args.command == "snippet-list":
        state = load_state(args.data)
        for snippet in list_snippets(state):
            print(f"{snippet.id} {snippet.title}")
        return 0


    if args.command == "snippet-search":
        state = load_state(args.data)
        for snippet in search_snippets(state, args.query):
            print(f"{snippet.id} {snippet.title}")
        return 0


    if args.command == "snippet-export":
        state = load_state(args.data)
        print(json.dumps(export_snippets(state), ensure_ascii=False, sort_keys=True))
        return 0


    if args.command == "checklist-add":
        state = load_state(args.data)
        checklist = create_checklist(state, args.name, args.description)
        save_state(args.data, state)
        print(checklist.id)
        return 0
    if args.command == "checklist-list":
        state = load_state(args.data)
        for checklist in list_checklists(state):
            print(f"{checklist.id} {checklist.name}")
        return 0


    if args.command == "checklist-item-add":
        state = load_state(args.data)
        item = add_checklist_item(state, args.checklist, args.text)
        save_state(args.data, state)
        print(item.id)
        return 0
    if args.command == "checklist-items":
        state = load_state(args.data)
        for item in list_checklist_items(state, args.checklist):
            mark = "x" if item.done else " "
            print(f"[{mark}] {item.id} {item.text}")
        return 0


    if args.command == "checklist-item-done":
        state = load_state(args.data)
        set_checklist_item_done(state, args.checklist, args.item, not args.undone)
        save_state(args.data, state)
        return 0
    if args.command == "checklist-progress":
        state = load_state(args.data)
        print(json.dumps(checklist_progress(state, args.checklist), ensure_ascii=False, sort_keys=True))
        return 0


    if args.command == "tag-list":
        state = load_state(args.data)
        for tag in collect_tags(state):
            print(tag)
        return 0


    if args.command == "search":
        state = load_state(args.data)
        print(json.dumps(search_all(state, args.query), ensure_ascii=False, sort_keys=True))
        return 0


    if args.command == "review":
        state = load_state(args.data)
        print(json.dumps(daily_review(state), ensure_ascii=False, sort_keys=True))
        return 0


    if args.command == "weekly-report":
        state = load_state(args.data)
        print(json.dumps(weekly_report(state), ensure_ascii=False, sort_keys=True))
        return 0


    if args.command == "self-check":
        result = self_check()
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0 if result.get("ok") else 1

    parser.print_help()
    return 0


def state_to_dict(state: WorkbenchState) -> dict:
    return state.to_dict()


if __name__ == "__main__":
    raise SystemExit(main())
