from __future__ import annotations

from collections.abc import Iterable

from .models import Note, Task, WorkbenchState, generate_short_id, utc_now, Snippet, ProjectChecklist, ChecklistItem
from .validation import normalize_tags, require_text, validate_task_priority, validate_task_status
from .selfcheck import self_check
from .errors import WorkbenchError, NotFoundError, ValidationError, friendly_message
from .redaction import redact_export
from .suggestions import suggest_next_actions
from .recurring import next_occurrence, generate_occurrences
from .templates import note_template, task_template, checklist_template
from .views import SavedView, add_view, find_view
from .reports import daily_review, weekly_report, export_markdown
from .history import UndoStack
from .integrity import check_integrity, repair_state
from .migrations import migrate_state, CURRENT_SCHEMA_VERSION
from .backup import create_backup, backup_name, restore_backup
from .dataio import import_state, import_state_file, export_state, export_records, export_tasks_csv, export_notes_csv, import_text
from .settings import WorkbenchSettings, default_settings, load_settings, validate_settings
from .renderers import render_table, render_note_detail, render_task_detail
from .dateutils import parse_date, format_date, days_until, is_overdue


def create_note(state: WorkbenchState, title: str, body: str, tags: list[str] | None = None) -> Note:
    existing_ids = {note.id for note in state.notes}
    now = utc_now()
    note = Note(
        id=generate_short_id("note", existing_ids),
        title=require_text(title, "title"),
        body=body,
        tags=normalize_tags(tags),
        created_at=now,
        updated_at=now,
    )
    state.notes.append(note)
    return note


def list_notes(state: WorkbenchState, include_archived: bool = False) -> list[Note]:
    return [note for note in state.notes if include_archived or not note.archived]


def get_note(state: WorkbenchState, note_id: str) -> Note:
    for note in state.notes:
        if note.id == note_id:
            return note
    raise ValueError(f"Unknown note ID: {note_id}")


def update_note(
    state: WorkbenchState,
    note_id: str,
    title: str | None = None,
    body: str | None = None,
    tags: list[str] | None = None,
) -> Note:
    note = get_note(state, note_id)
    if title is not None:
        note.title = require_text(title, "title")
    if body is not None:
        note.body = body
    if tags is not None:
        note.tags = normalize_tags(tags)
    note.updated_at = utc_now()
    return note


def archive_note(state: WorkbenchState, note_id: str) -> Note:
    note = get_note(state, note_id)
    note.archived = True
    note.updated_at = utc_now()
    return note


def restore_note(state: WorkbenchState, note_id: str) -> Note:
    note = get_note(state, note_id)
    note.archived = False
    note.updated_at = utc_now()
    return note


def create_task(
    state: WorkbenchState,
    title: str,
    priority: str = "normal",
    owner: str = "",
    due_date: str = "",
    tags: list[str] | None = None,
) -> Task:
    existing_ids = {task.id for task in state.tasks}
    now = utc_now()
    task = Task(
        id=generate_short_id("task", existing_ids),
        title=require_text(title, "title"),
        priority=validate_task_priority(priority),
        owner=owner,
        due_date=due_date,
        tags=normalize_tags(tags),
        created_at=now,
        updated_at=now,
    )
    state.tasks.append(task)
    return task


def list_tasks(state: WorkbenchState) -> list[Task]:
    return list(state.tasks)


def get_task(state: WorkbenchState, task_id: str) -> Task:
    for task in state.tasks:
        if task.id == task_id:
            return task
    raise ValueError(f"Unknown task ID: {task_id}")


def update_task_status(state: WorkbenchState, task_id: str, status: str) -> Task:
    task = get_task(state, task_id)
    task.status = validate_task_status(status)
    task.updated_at = utc_now()
    return task


def filter_tasks(
    state: WorkbenchState,
    status: str | None = None,
    owner: str | None = None,
    priority: str | None = None,
    tag: str | None = None,
    due_from: str | None = None,
    due_to: str | None = None,
) -> list[Task]:
    tasks = list_tasks(state)
    if status:
        validate_task_status(status)
        tasks = [task for task in tasks if task.status == status]
    if owner:
        tasks = [task for task in tasks if task.owner == owner]
    if priority:
        validate_task_priority(priority)
        tasks = [task for task in tasks if task.priority == priority]
    if tag:
        normalized = normalize_tags([tag])[0]
        tasks = [task for task in tasks if normalized in task.tags]
    if due_from:
        tasks = [task for task in tasks if task.due_date and task.due_date >= due_from]
    if due_to:
        tasks = [task for task in tasks if task.due_date and task.due_date <= due_to]
    return tasks


def task_summary_counts(state: WorkbenchState) -> dict[str, dict[str, int]]:
    summary = {
        "status": {},
        "priority": {},
        "owner": {},
    }
    for task in state.tasks:
        summary["status"][task.status] = summary["status"].get(task.status, 0) + 1
        summary["priority"][task.priority] = summary["priority"].get(task.priority, 0) + 1
        owner = task.owner or "unassigned"
        summary["owner"][owner] = summary["owner"].get(owner, 0) + 1
    return summary


def create_snippet(state: WorkbenchState, title: str, language: str, body: str, tags: list[str] | None = None, source: str = "") -> Snippet:
    existing_ids = {snippet.id for snippet in state.snippets}
    new_snippet = Snippet(
        id=generate_short_id("snip", existing_ids),
        title=require_text(title, "title"),
        language=require_text(language, "language"),
        body=body,
        tags=normalize_tags(tags),
        source=source,
        created_at=utc_now(),
    )
    state.snippets.append(new_snippet)
    return new_snippet


def list_snippets(state: WorkbenchState) -> list[Snippet]:
    return list(state.snippets)


def search_snippets(state: WorkbenchState, query: str) -> list[Snippet]:
    needle = query.strip().lower()
    if not needle:
        return list(state.snippets)
    matches = []
    for snippet in state.snippets:
        haystack = " ".join([snippet.title, snippet.language, snippet.body, " ".join(snippet.tags)]).lower()
        if needle in haystack:
            matches.append(snippet)
    return matches


def export_snippets(state: WorkbenchState) -> list[dict]:
    return [snippet.to_dict() for snippet in state.snippets]


def create_checklist(state: WorkbenchState, name: str, description: str = "") -> ProjectChecklist:
    existing_ids = {checklist.id for checklist in state.checklists}
    checklist = ProjectChecklist(
        id=generate_short_id("chk", existing_ids),
        name=require_text(name, "name"),
        description=description,
    )
    state.checklists.append(checklist)
    return checklist


def list_checklists(state: WorkbenchState) -> list[ProjectChecklist]:
    return list(state.checklists)


def get_checklist(state: WorkbenchState, checklist_id: str) -> ProjectChecklist:
    for checklist in state.checklists:
        if checklist.id == checklist_id:
            return checklist
    raise ValueError(f"Unknown checklist ID: {checklist_id}")


def add_checklist_item(state: WorkbenchState, checklist_id: str, text: str) -> ChecklistItem:
    checklist = get_checklist(state, checklist_id)
    existing_ids = {item.id for item in checklist.items}
    item = ChecklistItem(
        id=generate_short_id("item", existing_ids),
        text=require_text(text, "text"),
    )
    checklist.items.append(item)
    checklist.updated_at = utc_now()
    return item


def list_checklist_items(state: WorkbenchState, checklist_id: str) -> list[ChecklistItem]:
    return list(get_checklist(state, checklist_id).items)


def set_checklist_item_done(state: WorkbenchState, checklist_id: str, item_id: str, done: bool = True) -> ChecklistItem:
    checklist = get_checklist(state, checklist_id)
    for item in checklist.items:
        if item.id == item_id:
            item.done = bool(done)
            checklist.updated_at = utc_now()
            return item
    raise ValueError(f"Unknown checklist item ID: {item_id}")


def checklist_progress(state: WorkbenchState, checklist_id: str) -> dict:
    checklist = get_checklist(state, checklist_id)
    return {
        "total": checklist.total_items,
        "completed": checklist.completed_items,
        "percent": checklist.progress_percent,
    }


def log_event(events: list[dict], action: str, record_type: str, record_id: str) -> dict:
    entry = {
        "action": action,
        "record_type": record_type,
        "record_id": record_id,
        "at": utc_now(),
    }
    events.append(entry)
    return entry


def recent_events(events: list[dict], limit: int = 10) -> list[dict]:
    if limit <= 0:
        return []
    return list(events[-limit:])


def collect_tags(state: WorkbenchState) -> list[str]:
    tags: set[str] = set()
    for note in state.notes:
        tags.update(note.tags)
    for task in state.tasks:
        tags.update(task.tags)
    for snippet in state.snippets:
        tags.update(snippet.tags)
    return sorted(tags)


def tag_summary(state: WorkbenchState) -> dict[str, int]:
    counts: dict[str, int] = {}
    for collection in (state.notes, state.tasks, state.snippets):
        for record in collection:
            for tag in record.tags:
                counts[tag] = counts.get(tag, 0) + 1
    return counts


def search_all(state: WorkbenchState, query: str) -> dict[str, list[str]]:
    needle = query.strip().lower()
    results: dict[str, list[str]] = {"notes": [], "tasks": [], "snippets": [], "checklists": []}
    if not needle:
        return results
    for note in state.notes:
        if needle in " ".join([note.title, note.body, " ".join(note.tags)]).lower():
            results["notes"].append(note.id)
    for task in state.tasks:
        if needle in " ".join([task.title, task.owner, " ".join(task.tags)]).lower():
            results["tasks"].append(task.id)
    for snippet in state.snippets:
        if needle in " ".join([snippet.title, snippet.language, snippet.body, " ".join(snippet.tags)]).lower():
            results["snippets"].append(snippet.id)
    for checklist in state.checklists:
        if needle in " ".join([checklist.name, checklist.description]).lower():
            results["checklists"].append(checklist.id)
    return results


def plan_mutation(action: str, target: str, details: str = "") -> dict:
    return {
        "action": action,
        "target": target,
        "details": details,
        "applied": False,
    }


def describe_plan(plan: dict) -> str:
    suffix = f" ({plan['details']})" if plan.get("details") else ""
    return f"DRY-RUN {plan['action']} {plan['target']}{suffix}"


def build_task_index(state: WorkbenchState) -> dict:
    return {task.id: task for task in state.tasks}


def find_task_fast(index: dict, task_id: str):
    task = index.get(task_id)
    if task is None:
        raise ValueError(f"Unknown task ID: {task_id}")
    return task

