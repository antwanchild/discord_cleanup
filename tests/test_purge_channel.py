import asyncio
import logging
import types
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, Mock, patch

from tests.support import isolated_module_import


class PurgeChannelTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        class HTTPException(Exception):
            def __init__(self, status, retry_after=3):
                self.status = status
                self.retry_after = retry_after

        self.discord = types.SimpleNamespace(
            Forbidden=type("Forbidden", (Exception,), {}),
            errors=types.SimpleNamespace(HTTPException=HTTPException),
        )
        self.message_sequence = 0
        self.now = datetime(2026, 10, 17, tzinfo=timezone.utc)
        self.bulk_cutoff = self.now - timedelta(days=14)
        self.cleanup = self.enterContext(
            isolated_module_import(
                "cleanup",
                {
                    "discord": self.discord,
                    "config": types.SimpleNamespace(
                        BOT_VERSION="test",
                        CLEAN_TIMES=[],
                        DEFAULT_RETENTION=7,
                        LOG_CHANNEL_ID=1,
                        RETRY_DELAY=3,
                        WARN_UNCONFIGURED=False,
                        raw_channels=[],
                        log=logging.getLogger("test-purge"),
                    ),
                    "stats": types.SimpleNamespace(
                        **{
                            name: Mock()
                            for name in (
                                "record_channel_history",
                                "update_stats",
                                "load_stats",
                                "save_last_run",
                            )
                        }
                    ),
                    "utils": types.SimpleNamespace(
                        **{
                            name: Mock()
                            for name in (
                                "get_next_run_str",
                                "setup_run_log",
                                "update_health",
                            )
                        }
                    ),
                },
            )
        )
        self.sleep = self.enterContext(
            patch.object(self.cleanup.asyncio, "sleep", new_callable=AsyncMock)
        )

    def _message(self, age):
        self.message_sequence += 1
        created_at = self.now - timedelta(days=age)
        return types.SimpleNamespace(
            id=self._snowflake(created_at) + self.message_sequence,
            created_at=created_at,
            delete=AsyncMock(),
        )

    @staticmethod
    def _snowflake(moment):
        return (int(moment.timestamp() * 1000) - 1420070400000) << 22

    def _channel(self, *messages, history_errors=()):
        remaining = list(messages)
        errors = iter(history_errors)

        async def history(*, limit, before):
            error = next(errors, None)
            if error is not None:
                raise error
            before_id = (
                self._snowflake(before) if isinstance(before, datetime) else before.id
            )
            for message in sorted(
                [m for m in remaining if m.id < before_id],
                key=lambda message: message.id,
                reverse=True,
            )[:limit]:
                yield message

        async def delete_messages(batch):
            for message in batch:
                remaining.remove(message)

        for message in messages:
            message.delete.side_effect = lambda m=message: remaining.remove(m)
        return types.SimpleNamespace(
            name="general",
            guild=types.SimpleNamespace(me=object()),
            permissions_for=Mock(
                return_value=types.SimpleNamespace(
                    read_message_history=True,
                    manage_messages=True,
                )
            ),
            history=Mock(side_effect=history),
            delete_messages=AsyncMock(side_effect=delete_messages),
        )

    async def _purge(self, channel, **options):
        return await self.cleanup.purge_channel(
            channel, 7, self.bulk_cutoff, self.now, **options
        )

    async def test_deep_progress_logs_during_batch_and_counts_only_deep_deletions(self):
        clock = [0.0]

        async def advance(seconds):
            clock[0] += seconds

        self.sleep.side_effect = advance
        bulk = self._message(8)
        deep = [self._message(20 + index / 100) for index in range(35)]
        channel = self._channel(bulk, *deep)
        with patch.object(self.cleanup, "monotonic", side_effect=lambda: clock[0]):
            with self.assertLogs("test-purge", level="INFO") as logs:
                result = await self._purge(channel, deep_clean=True)
        progress = [line for line in logs.output if "— deep clean " in line]
        self.assertEqual(len(progress), 3)
        self.assertIn(
            "#general — deep clean started | Deleted: 0 | Elapsed: 0s", progress[0]
        )
        self.assertIn("deep clean running | Deleted: 30 | Elapsed: 30s", progress[1])
        self.assertIn("deep clean complete | Deleted: 35 | Elapsed: 37s", progress[2])
        self.assertEqual(result["count"], 36)

    async def test_deep_progress_dry_run_does_not_claim_deletions(self):
        channel = self._channel(self._message(8), self._message(20))
        with self.assertLogs("test-purge", level="INFO") as logs:
            result = await self._purge(channel, deep_clean=True, dry_run=True)
        progress = [line for line in logs.output if "— deep clean " in line]
        self.assertEqual(len(progress), 2)
        self.assertTrue(all("[DRY RUN]" in line for line in progress))
        self.assertIn("deep clean complete | Would delete: 1", progress[-1])
        self.assertFalse(any("Deleted:" in line for line in progress))
        self.assertEqual(result["count"], 2)
        self.sleep.assert_not_awaited()

    async def test_deep_progress_for_empty_channel_and_disabled_phase(self):
        with self.assertLogs("test-purge", level="INFO") as logs:
            await self._purge(self._channel(), deep_clean=True)
        self.assertTrue(
            any("deep clean complete | Deleted: 0" in line for line in logs.output)
        )
        with self.assertLogs("test-purge", level="INFO") as logs:
            await self._purge(self._channel())
        self.assertFalse(any("— deep clean " in line for line in logs.output))

    async def test_deep_progress_failure_reports_partial_count(self):
        first, second = self._message(20), self._message(21)
        channel = self._channel(first, second)
        second.delete.side_effect = self.discord.errors.HTTPException(500)
        with self.assertLogs("test-purge", level="INFO") as logs:
            result = await self._purge(channel, deep_clean=True)
        self.assertEqual(result["count"], 1)
        self.assertTrue(
            any("deep clean stopped | Deleted: 1" in line for line in logs.output)
        )
        self.assertFalse(any("deep clean complete" in line for line in logs.output))

    async def test_deep_progress_cancellation_reports_partial_count(self):
        first, second = self._message(20), self._message(21)
        channel = self._channel(first, second)
        second.delete.side_effect = asyncio.CancelledError()
        with self.assertLogs("test-purge", level="INFO") as logs:
            with self.assertRaises(asyncio.CancelledError):
                await self._purge(channel, deep_clean=True)
        self.assertTrue(
            any("deep clean cancelled | Deleted: 1" in line for line in logs.output)
        )
        self.assertFalse(any("deep clean complete" in line for line in logs.output))

    async def test_deep_progress_cancellation_during_retry_wait(self):
        first, second = self._message(20), self._message(21)
        channel = self._channel(first, second)
        second.delete.side_effect = self.discord.errors.HTTPException(429, 31)

        async def cancel_wait(seconds):
            if seconds == 31:
                raise asyncio.CancelledError()

        self.sleep.side_effect = cancel_wait
        with self.assertLogs("test-purge", level="INFO") as logs:
            with self.assertRaises(asyncio.CancelledError):
                await self._purge(channel, deep_clean=True)
        self.assertTrue(
            any("deep clean cancelled | Deleted: 1" in line for line in logs.output)
        )
        self.assertFalse(any("deep clean complete" in line for line in logs.output))

    async def test_deep_progress_after_rate_limit_wait_preserves_counts(self):
        clock = [0.0]

        async def advance(seconds):
            clock[0] += seconds

        self.sleep.side_effect = advance
        first, second = self._message(20), self._message(21)
        channel = self._channel(first, second)
        delete_second = second.delete.side_effect

        async def retry_delete():
            if second.delete.await_count == 1:
                raise self.discord.errors.HTTPException(429, 31)
            delete_second()

        second.delete.side_effect = retry_delete
        with patch.object(self.cleanup, "monotonic", side_effect=lambda: clock[0]):
            with self.assertLogs("test-purge", level="INFO") as logs:
                result = await self._purge(channel, deep_clean=True)
        running = [line for line in logs.output if "deep clean running" in line]
        self.assertEqual(len(running), 1)
        self.assertIn("Deleted: 1 | Elapsed: 32s | Rate limits: 1", running[0])
        self.assertTrue(
            any("deep clean complete | Deleted: 2" in line for line in logs.output)
        )
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["rate_limits"], 1)

    async def test_bulk_delete_respects_retention_and_fourteen_day_boundary(self):
        recent, boundary, first, second, old = [
            self._message(age) for age in (3, 7, 8, 10, 14)
        ]
        channel = self._channel(recent, boundary, first, second, old)
        result = await self._purge(channel)
        channel.delete_messages.assert_awaited_once_with([first, second])
        for message in (recent, boundary, old):
            message.delete.assert_not_awaited()
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["oldest"], second.created_at)
        self.assertIsNone(result["error"])

    async def test_single_message_uses_individual_delete(self):
        message = self._message(8)
        channel = self._channel(message)
        result = await self._purge(channel)
        message.delete.assert_awaited_once()
        channel.delete_messages.assert_not_awaited()
        self.assertEqual(result["count"], 1)

    async def test_deep_clean_deletes_old_messages_individually(self):
        recent, old = self._message(3), self._message(20)
        channel = self._channel(recent, old)
        result = await self._purge(channel, deep_clean=True)
        old.delete.assert_awaited_once()
        recent.delete.assert_not_awaited()
        channel.delete_messages.assert_not_awaited()
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["oldest"], old.created_at)

    async def test_dry_run_counts_bulk_and_deep_messages_without_deletion_or_sleep(
        self,
    ):
        messages = [self._message(age) for age in (3, 8, 10, 20)]
        channel = self._channel(*messages)
        result = await self._purge(channel, dry_run=True, deep_clean=True)
        self.assertEqual(result["count"], 3)
        channel.delete_messages.assert_not_awaited()
        for message in messages:
            message.delete.assert_not_awaited()
        self.sleep.assert_not_awaited()

    async def test_rate_limit_retries_and_records_wait(self):
        message = self._message(8)
        channel = self._channel(
            message, history_errors=[self.discord.errors.HTTPException(429, 4)]
        )
        result = await self._purge(channel)
        self.assertEqual(result["rate_limits"], 1)
        self.assertEqual(result["count"], 1)
        self.sleep.assert_any_await(4)
        message.delete.assert_awaited_once()

    async def test_missing_permissions_skip_history_and_deletion(self):
        for permission in ("read_message_history", "manage_messages"):
            with self.subTest(permission=permission):
                channel = self._channel(self._message(8))
                setattr(channel.permissions_for.return_value, permission, False)
                result = await self._purge(channel)
                self.assertEqual(result["count"], -1)
                self.assertIn("Missing", result["error"])
                channel.history.assert_not_called()
                channel.delete_messages.assert_not_awaited()

    async def test_forbidden_returns_error(self):
        channel = self._channel(history_errors=[self.discord.Forbidden()])
        result = await self._purge(channel)
        self.assertEqual(result["count"], -1)
        self.assertIn("Forbidden", result["error"])
        self.sleep.assert_not_awaited()

    async def test_deep_clean_with_long_retention_reaches_eligible_history(self):
        retained = [self._message(15 + index / 100) for index in range(60)]
        expired = self._message(31)
        channel = self._channel(*retained, expired)
        result = await self.cleanup.purge_channel(
            channel, 30, self.bulk_cutoff, self.now, deep_clean=True
        )
        self.assertEqual(result["count"], 1)
        expired.delete.assert_awaited_once()
        for message in retained:
            message.delete.assert_not_awaited()

    async def test_dry_run_paginates_bulk_and_deep_history(self):
        bulk = [self._message(8 + index / 100) for index in range(225)]
        deep = [self._message(20 + index / 100) for index in range(125)]
        channel = self._channel(*bulk, *deep)
        result = await self._purge(channel, dry_run=True, deep_clean=True)
        self.assertEqual(result["count"], 350)
        self.assertEqual(result["oldest"], deep[-1].created_at)
        for message in bulk + deep:
            message.delete.assert_not_awaited()
        channel.delete_messages.assert_not_awaited()
        self.sleep.assert_not_awaited()

    async def test_deep_forbidden_stops_without_refetching(self):
        message = self._message(20)
        channel = self._channel(message)
        message.delete.side_effect = self.discord.Forbidden()
        result = await self._purge(channel, deep_clean=True)
        self.assertEqual(result["count"], -1)
        self.assertIn("Forbidden", result["error"])
        message.delete.assert_awaited_once()
        self.assertEqual(channel.history.call_count, 2)

    async def test_deep_http_failure_preserves_partial_deletions(self):
        first, second = self._message(20), self._message(21)
        channel = self._channel(first, second)
        second.delete.side_effect = self.discord.errors.HTTPException(500)
        result = await self._purge(channel, deep_clean=True)
        self.assertEqual(result["count"], 1)
        self.assertIn("HTTP error during deep clean", result["error"])
        self.assertEqual(result["oldest"], first.created_at)
        second.delete.assert_awaited_once()

    async def test_bulk_http_failure_reports_error(self):
        channel = self._channel(history_errors=[self.discord.errors.HTTPException(500)])
        result = await self._purge(channel, deep_clean=True)
        self.assertEqual(result["count"], -1)
        self.assertIn("HTTP error during bulk delete", result["error"])
        self.assertEqual(channel.history.call_count, 1)

    async def test_cancellation_propagates_from_history_and_deep_delete(self):
        channel = self._channel(history_errors=[asyncio.CancelledError()])
        with self.assertRaises(asyncio.CancelledError):
            await self._purge(channel, deep_clean=True)
        message = self._message(20)
        channel = self._channel(message)
        message.delete.side_effect = asyncio.CancelledError()
        with self.assertRaises(asyncio.CancelledError):
            await self._purge(channel, deep_clean=True)
        message.delete.assert_awaited_once()

    async def test_deep_rate_limit_retries_without_double_counting(self):
        first, second = self._message(20), self._message(21)
        channel = self._channel(first, second)
        delete_second = second.delete.side_effect

        # The successful retry must remove the message, as Discord would.
        async def retry_delete():
            if second.delete.await_count == 1:
                raise self.discord.errors.HTTPException(429, 4)
            delete_second()

        second.delete.side_effect = retry_delete
        result = await self._purge(channel, deep_clean=True)
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["rate_limits"], 1)
        self.assertIsNone(result["error"])
        first.delete.assert_awaited_once()
        self.assertEqual(second.delete.await_count, 2)
        self.sleep.assert_any_await(4)

    async def test_dry_run_cursor_handles_messages_with_same_timestamp(self):
        messages = [self._message(8) for _ in range(225)]
        channel = self._channel(*messages)
        result = await self._purge(channel, dry_run=True)
        self.assertEqual(result["count"], 225)
        cursors = [call.kwargs["before"] for call in channel.history.call_args_list]
        self.assertTrue(any(not isinstance(cursor, datetime) for cursor in cursors))
