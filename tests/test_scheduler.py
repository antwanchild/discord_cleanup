import logging
import os
import tempfile
import threading
import types
import unittest
from datetime import datetime, timezone
from unittest.mock import Mock, patch

from tests.support import isolated_module_import


class SchedulerTests(unittest.TestCase):
    def _build_config_stub(self, config_dir: str):
        return types.SimpleNamespace(
            config_lock=threading.Lock(),
            CONFIG_DIR=config_dir,
            CLEAN_TIMES=["03:00"],
            SCHEDULE_SKIP_DATES=[],
            SCHEDULE_SKIP_WEEKDAYS=[],
            log=logging.getLogger("test-scheduler"),
        )

    def test_update_schedule_rewrites_env_and_in_memory_config(self):
        with tempfile.TemporaryDirectory() as tempdir:
            env_path = os.path.join(tempdir, ".env.discord_cleanup")
            with open(env_path, "w") as f:
                f.write("CLEAN_TIME=03:00\nLOG_LEVEL=INFO\n")

            config_stub = self._build_config_stub(tempdir)
            with isolated_module_import(
                "scheduler", {"config": config_stub}
            ) as scheduler:
                success, message, reschedule_error = scheduler.update_schedule(
                    ["05:00", "23:15"]
                )

            self.assertTrue(success)
            self.assertEqual(message, "05:00,23:15")
            self.assertIsNone(reschedule_error)
            self.assertEqual(config_stub.CLEAN_TIMES, ["05:00", "23:15"])
            with open(env_path, "r") as f:
                self.assertIn("CLEAN_TIME=05:00,23:15", f.read())

    def test_update_schedule_rejects_invalid_times_without_writing(self):
        with tempfile.TemporaryDirectory() as tempdir:
            env_path = os.path.join(tempdir, ".env.discord_cleanup")
            original = "CLEAN_TIME=03:00\n"
            with open(env_path, "w") as f:
                f.write(original)

            config_stub = self._build_config_stub(tempdir)
            with isolated_module_import(
                "scheduler", {"config": config_stub}
            ) as scheduler:
                success, message, reschedule_error = scheduler.update_schedule(
                    ["25:00"]
                )

            self.assertFalse(success)
            self.assertIn("is not a valid time", message)
            self.assertIsNone(reschedule_error)
            self.assertEqual(config_stub.CLEAN_TIMES, ["03:00"])
            with open(env_path, "r") as f:
                self.assertEqual(f.read(), original)

    def test_matches_schedule_exception_detects_dates_and_weekdays(self):
        with tempfile.TemporaryDirectory() as tempdir:
            config_stub = self._build_config_stub(tempdir)
            config_stub.SCHEDULE_SKIP_DATES = ["2026-04-20"]
            config_stub.SCHEDULE_SKIP_WEEKDAYS = ["thu"]

            with isolated_module_import(
                "scheduler", {"config": config_stub}
            ) as scheduler:
                self.assertTrue(
                    scheduler._matches_schedule_exception(datetime(2026, 4, 20, 3, 0))[
                        0
                    ]
                )
                self.assertTrue(
                    scheduler._matches_schedule_exception(datetime(2026, 4, 23, 3, 0))[
                        0
                    ]
                )
                self.assertFalse(
                    scheduler._matches_schedule_exception(datetime(2026, 4, 21, 3, 0))[
                        0
                    ]
                )

    def test_running_task_next_run_skips_blackout_dates_and_weekdays(self):
        config = self._build_config_stub("unused")
        config.CLEAN_TIMES = ["03:00", "12:00"]
        config.SCHEDULE_SKIP_DATES = ["2026-04-20"]
        config.SCHEDULE_SKIP_WEEKDAYS = ["tue"]
        task = Mock(next_iteration=datetime(2026, 4, 20, 3, tzinfo=timezone.utc))
        task.is_running.return_value = True
        with isolated_module_import("scheduler", {"config": config}) as scheduler:
            with patch.object(scheduler, "datetime", wraps=datetime) as clock:
                clock.now.return_value = datetime(2026, 4, 20, 2, tzinfo=timezone.utc)
                self.assertEqual(
                    scheduler.get_next_run_str(task, timezone.utc),
                    "2026-04-22 03:00 AM",
                )

    def test_next_run_reports_all_weekdays_skipped_with_or_without_task(self):
        config = self._build_config_stub("unused")
        config.SCHEDULE_SKIP_WEEKDAYS = [
            "mon",
            "tue",
            "wed",
            "thu",
            "fri",
            "sat",
            "sun",
        ]
        task = Mock(next_iteration=datetime(2026, 4, 20, 3, tzinfo=timezone.utc))
        task.is_running.return_value = True
        with isolated_module_import("scheduler", {"config": config}) as scheduler:
            for running_task in (None, task):
                self.assertEqual(
                    scheduler.get_next_run_str(running_task, timezone.utc),
                    "No scheduled runs",
                )

    def test_running_task_retains_allowed_next_iteration(self):
        config = self._build_config_stub("unused")
        task = Mock(next_iteration=datetime(2026, 4, 20, 12, tzinfo=timezone.utc))
        task.is_running.return_value = True
        with isolated_module_import("scheduler", {"config": config}) as scheduler:
            self.assertEqual(
                scheduler.get_next_run_str(task, timezone.utc),
                "2026-04-20 12:00 PM",
            )

    def test_empty_schedule_reports_no_scheduled_runs(self):
        config = self._build_config_stub("unused")
        config.CLEAN_TIMES = []
        with isolated_module_import("scheduler", {"config": config}) as scheduler:
            self.assertEqual(scheduler.get_next_run_str(), "No scheduled runs")


if __name__ == "__main__":
    unittest.main()
