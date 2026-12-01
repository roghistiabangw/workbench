from __future__ import annotations

import tempfile
from pathlib import Path

from .models import WorkbenchState
from .storage import load_state, save_state


def self_check() -> dict:
    state = WorkbenchState()
    results = {"models": True, "storage": False, "summary": False}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "selfcheck.json"
        save_state(path, state)
        reloaded = load_state(path)
        results["storage"] = reloaded.summary_counts() == state.summary_counts()
    results["summary"] = set(state.summary_counts()) == {"notes", "tasks", "snippets", "checklists"}
    results["ok"] = all(value for _, value in results.items())
    return results
