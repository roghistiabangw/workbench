# Workbench

Workbench is a small Python toolkit for local notes, tasks, snippets, project
checklists, and lightweight reports. It is intentionally dependency-free and
stores data in JSON so the project can stay easy to inspect, test, and extend.

## Quick Start

```bash
python -m workbench.cli demo
python -m workbench.cli summary
```

## Project Shape

- `workbench/models.py` contains the domain records.
- `workbench/storage.py` handles JSON loading and saving.
- `workbench/cli.py` provides the command line entrypoint.
- `tests/` contains standard-library unit tests.

The repository is planned as an incremental multi-file project. Each stage
should make one cohesive improvement and keep tests passing.


## Quickstart

```
python -m workbench demo
python -m workbench note-add --title "First" --body "Hello"
python -m workbench note-list
```


## Workflows

- Daily notes: `note-add`, then `note-list` and `note-show`.
- Task review: `task-add`, `task-status`, and `task-list --status todo`.
- Snippet capture: `snippet-add` and `snippet-search`.
- Project checklists: `checklist-add`, `checklist-item-add`, `checklist-progress`.


## Status

Core features implemented: notes, tasks, snippets, checklists, reports, and self-check.
