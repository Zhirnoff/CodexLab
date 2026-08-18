from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.service import complete_task, get_task, list_tasks


SAMPLE_TASKS = [
    {
        "id": 1,
        "title": "Write launch recap",
        "description": "Draft a short internal summary of the product launch.",
        "status": "open",
        "priority": "high",
        "created_at": "2026-02-25T16:00:00+00:00",
        "completed_at": None,
    },
    {
        "id": 2,
        "title": "Fix login redirect",
        "description": "Resolve the redirect loop after the OAuth callback.",
        "status": "done",
        "priority": "high",
        "created_at": "2026-02-20T14:30:00+00:00",
        "completed_at": "2026-02-21T09:15:00+00:00",
    },
    {
        "id": 3,
        "title": "Archive weekly report",
        "description": "Move the final report into the shared archive folder.",
        "status": "open",
        "priority": "low",
        "created_at": "2026-03-01T08:20:00+00:00",
        "completed_at": None,
    },
]


class TaskServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_file = Path(self.temp_dir.name) / "tasks.json"
        self.data_file.write_text(json.dumps(SAMPLE_TASKS), encoding="utf-8")
        self.data_file_patch = patch("app.store.DATA_FILE", self.data_file)
        self.data_file_patch.start()

    def tearDown(self) -> None:
        self.data_file_patch.stop()
        self.temp_dir.cleanup()

    def test_list_tasks_filters_by_status(self) -> None:
        self.assertEqual([task["id"] for task in list_tasks(status="open")], [1, 3])
        self.assertEqual([task["id"] for task in list_tasks(status="done")], [2])

    def test_list_tasks_searches_title_and_description_case_insensitively(self) -> None:
        self.assertEqual([task["id"] for task in list_tasks(q="LAUNCH")], [1])
        self.assertEqual([task["id"] for task in list_tasks(q="oauth")], [2])

    def test_list_tasks_combines_status_and_search_filters(self) -> None:
        self.assertEqual([task["id"] for task in list_tasks(status="open", q="report")], [3])
        self.assertEqual(list_tasks(status="done", q="report"), [])

    def test_list_tasks_without_filters_returns_all_tasks(self) -> None:
        self.assertEqual([task["id"] for task in list_tasks()], [1, 2, 3])

    def test_complete_task_persists_updated_state(self) -> None:
        completed = complete_task(1)

        self.assertIsNotNone(completed)
        self.assertEqual(completed["status"], "done")
        self.assertIsNotNone(completed["completed_at"])
        self.assertEqual(get_task(1), completed)

    def test_complete_task_with_unknown_id_does_not_change_storage(self) -> None:
        original_contents = self.data_file.read_text(encoding="utf-8")

        self.assertIsNone(complete_task(999))
        self.assertEqual(self.data_file.read_text(encoding="utf-8"), original_contents)


if __name__ == "__main__":
    unittest.main()
