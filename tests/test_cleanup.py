import types
import unittest
import asyncio
from unittest.mock import AsyncMock, Mock, patch

from tests.support import isolated_module_import


class BuildChannelMapTests(unittest.TestCase):
    def _discord_stub(self):
        class RateLimited(Exception):
            def __init__(self, retry_after=1.0):
                self.retry_after = retry_after

        class HTTPException(Exception):
            def __init__(self, status=500, message="http error"):
                super().__init__(message)
                self.status = status

        class Forbidden(Exception):
            pass

        return types.SimpleNamespace(
            Embed=object,
            Forbidden=Forbidden,
            errors=types.SimpleNamespace(
                RateLimited=RateLimited, HTTPException=HTTPException
            ),
        )

    def _cleanup_stubs(self, raw_channels):
        config_stub = types.SimpleNamespace(
            BOT_VERSION="1.0.0",
            CLEAN_TIMES=["05:45"],
            DEFAULT_RETENTION=7,
            LOG_CHANNEL_ID=1,
            RETRY_DELAY=1,
            WARN_UNCONFIGURED=False,
            log=types.SimpleNamespace(
                info=lambda *a, **k: None,
                warning=lambda *a, **k: None,
                error=lambda *a, **k: None,
                exception=lambda *a, **k: None,
            ),
            raw_channels=raw_channels,
        )
        stats_stub = types.SimpleNamespace(
            load_stats=lambda: {},
            save_last_run=lambda *_a, **_k: None,
            update_stats=lambda *_a, **_k: None,
            record_channel_history=lambda *_a, **_k: None,
        )
        utils_stub = types.SimpleNamespace(
            get_next_run_str=lambda: "tomorrow",
            setup_run_log=lambda *_a, **_k: None,
            update_health=lambda *_a, **_k: None,
        )
        return config_stub, stats_stub, utils_stub, self._discord_stub()

    def test_category_subchannel_with_same_days_is_not_marked_as_retention_override(
        self,
    ):
        config_stub, stats_stub, utils_stub, discord_stub = self._cleanup_stubs(
            [
                {"id": 10, "name": "Github", "type": "category", "days": 7},
                {
                    "id": 20,
                    "name": "build-bot",
                    "days": 7,
                    "notification_group": "Build Channels",
                },
                {"id": 21, "name": "build-fast", "days": 3},
            ]
        )

        with isolated_module_import(
            "cleanup",
            {
                "config": config_stub,
                "stats": stats_stub,
                "utils": utils_stub,
                "discord": discord_stub,
            },
        ) as cleanup:
            build_bot = types.SimpleNamespace(id=20, name="build-bot")
            build_fast = types.SimpleNamespace(id=21, name="build-fast")
            category = types.SimpleNamespace(
                id=10, text_channels=[build_bot, build_fast]
            )
            guild = types.SimpleNamespace(
                get_channel=lambda channel_id: {10: category}.get(channel_id)
            )

            channel_map = cleanup.build_channel_map(guild)

        self.assertFalse(channel_map[20]["is_override"])
        self.assertEqual(channel_map[20]["days"], 7)
        self.assertEqual(channel_map[20]["notification_group"], "Build Channels")
        self.assertTrue(channel_map[21]["is_override"])
        self.assertEqual(channel_map[21]["days"], 3)

    def test_build_channel_map_can_use_explicit_raw_channels(self):
        config_stub, stats_stub, utils_stub, discord_stub = self._cleanup_stubs([])

        with isolated_module_import(
            "cleanup",
            {
                "config": config_stub,
                "stats": stats_stub,
                "utils": utils_stub,
                "discord": discord_stub,
            },
        ) as cleanup:
            build_channel = types.SimpleNamespace(id=20, name="build-bot")
            category = types.SimpleNamespace(id=10, text_channels=[build_channel])
            guild = types.SimpleNamespace(
                get_channel=lambda channel_id: {10: category}.get(channel_id)
            )

            channel_map = cleanup.build_channel_map(
                guild,
                raw_channels=[
                    {"id": 10, "name": "Github", "type": "category", "days": 7},
                    {"id": 20, "name": "build-bot", "days": 4},
                ],
            )

        self.assertEqual(channel_map[20]["days"], 4)
        self.assertTrue(channel_map[20]["is_override"])

    def test_standalone_channel_uses_configured_category_default(self):
        config_stub, stats_stub, utils_stub, discord_stub = self._cleanup_stubs([])

        with isolated_module_import(
            "cleanup",
            {
                "config": config_stub,
                "stats": stats_stub,
                "utils": utils_stub,
                "discord": discord_stub,
            },
        ) as cleanup:
            category = types.SimpleNamespace(id=10, name="Github", text_channels=[])
            channel = types.SimpleNamespace(id=20, name="build-bot", category=category)
            guild = types.SimpleNamespace(
                get_channel=lambda channel_id: {10: category, 20: channel}.get(
                    channel_id
                )
            )

            channel_map = cleanup.build_channel_map(
                guild,
                raw_channels=[
                    {"id": 10, "name": "Github", "type": "category", "days": 14},
                    {"id": 20, "name": "build-bot", "days": 7},
                ],
            )

        self.assertEqual(channel_map[20]["category_name"], "Github")
        self.assertEqual(channel_map[20]["category_default"], 14)

    def test_daily_breakdown_keeps_channels_separate(self):
        config_stub, stats_stub, utils_stub, discord_stub = self._cleanup_stubs([])

        with isolated_module_import(
            "cleanup",
            {
                "config": config_stub,
                "stats": stats_stub,
                "utils": utils_stub,
                "discord": discord_stub,
            },
        ) as cleanup:
            lines = cleanup._build_breakdown_lines(
                [
                    (
                        "build-bot",
                        {
                            "count": 12,
                            "notification_group": "Build Channels",
                            "is_override": False,
                            "deep_clean": False,
                            "days": 7,
                        },
                    ),
                    (
                        "build-docs",
                        {
                            "count": 8,
                            "notification_group": "Build Channels",
                            "is_override": False,
                            "deep_clean": False,
                            "days": 7,
                        },
                    ),
                    (
                        "discord-cleanup-gh",
                        {
                            "count": 5,
                            "notification_group": None,
                            "is_override": False,
                            "deep_clean": False,
                            "days": 7,
                        },
                    ),
                ]
            )

        self.assertEqual(lines[0], "\u3000🗑️ `#build-bot` — **12** deleted")
        self.assertEqual(lines[1], "\u3000🗑️ `#build-docs` — **8** deleted")
        self.assertEqual(lines[2], "\u3000🗑️ `#discord-cleanup-gh` — **5** deleted")

    def test_purge_all_channel_returns_specific_forbidden_error(self):
        config_stub, stats_stub, utils_stub, discord_stub = self._cleanup_stubs([])

        with isolated_module_import(
            "cleanup",
            {
                "config": config_stub,
                "stats": stats_stub,
                "utils": utils_stub,
                "discord": discord_stub,
            },
        ) as cleanup:

            class FailingHistory:
                def __aiter__(self):
                    return self

                async def __anext__(self):
                    raise discord_stub.Forbidden()

            permissions = types.SimpleNamespace(
                read_message_history=True, manage_messages=True
            )
            guild = types.SimpleNamespace(me=object())
            channel = types.SimpleNamespace(
                name="build-bot",
                guild=guild,
                permissions_for=lambda _member: permissions,
                history=lambda **_kwargs: FailingHistory(),
            )

            result = asyncio.run(cleanup.purge_all_channel(channel))

        self.assertEqual(result["count"], 0)
        self.assertEqual(result["error"], "Forbidden — check bot permissions")

    def test_run_cleanup_ignores_save_last_run_io_failures(self):
        config_stub, stats_stub, utils_stub, discord_stub = self._cleanup_stubs([])
        config_stub.LOG_CHANNEL_ID = 1

        class DummyEmbed:
            def __init__(
                self, title=None, description=None, color=None, timestamp=None
            ):
                self.title = title
                self.description = description
                self.color = color
                self.timestamp = timestamp
                self._footer = {}

            def add_field(self, *, name, value, inline=False):
                return None

            def set_footer(self, *, text):
                self._footer = {"text": text}
                return self

        discord_stub.Embed = DummyEmbed

        def save_last_run_stub(*_a, **_k):
            raise OSError("disk full")

        stats_stub.save_last_run = Mock(side_effect=save_last_run_stub)
        stats_stub.update_stats = lambda *_a, **_k: None
        stats_stub.record_channel_history = lambda *_a, **_k: None
        stats_stub.load_stats = lambda: {
            "all_time": {"deleted": 0, "runs": 0},
            "rolling_30": {"deleted": 0, "runs": 0},
            "monthly": {"deleted": 0, "runs": 0},
        }
        utils_stub.setup_run_log = lambda *_a, **_k: None
        utils_stub.update_health = lambda *_a, **_k: None
        utils_stub.get_next_run_str = lambda: "tomorrow"
        notifications_stub = types.SimpleNamespace(
            safe_send_embed=AsyncMock(return_value=True),
        )

        with isolated_module_import(
            "cleanup",
            {
                "config": config_stub,
                "stats": stats_stub,
                "utils": utils_stub,
                "discord": discord_stub,
                "notifications": notifications_stub,
            },
        ) as cleanup:
            bot = types.SimpleNamespace(get_channel=lambda _channel_id: object())
            guild = types.SimpleNamespace(
                name="test-guild", get_channel=lambda *_a, **_k: None
            )

            with patch.object(cleanup.log, "exception") as unexpected:
                asyncio.run(cleanup.run_cleanup(bot, guild, raw_channels=[]))
            unexpected.assert_not_called()
            stats_stub.save_last_run.assert_called_once()
            self.assertEqual(
                stats_stub.save_last_run.call_args.args[0]["status"], "clean"
            )
            notifications_stub.safe_send_embed.assert_awaited_once()
            self.assertEqual(
                notifications_stub.safe_send_embed.await_args.kwargs["context"],
                "daily cleanup report",
            )

    def test_run_cleanup_reports_partial_deletion_error_as_warning(self):
        config, stats, utils, discord = self._cleanup_stubs([])
        stats.save_last_run = Mock()
        stats.update_stats = Mock()
        stats.load_stats = lambda: {
            "all_time": {"deleted": 1, "runs": 1},
            "monthly": {"deleted": 1, "runs": 1},
        }
        discord.Embed = Mock
        notifications = types.SimpleNamespace(safe_send_embed=AsyncMock())
        channel = types.SimpleNamespace(id=20, name="general")
        guild = types.SimpleNamespace(name="test", get_channel=lambda _id: channel)
        bot = types.SimpleNamespace(get_channel=lambda _id: object())
        channel_config = {
            "days": 7,
            "is_override": False,
            "category_name": None,
            "deep_clean": True,
        }
        with isolated_module_import(
            "cleanup",
            {
                "config": config,
                "stats": stats,
                "utils": utils,
                "discord": discord,
                "notifications": notifications,
            },
        ) as cleanup:
            with (
                patch.object(
                    cleanup, "build_channel_map", return_value={20: channel_config}
                ),
                patch.object(
                    cleanup,
                    "purge_channel",
                    new=AsyncMock(
                        return_value={
                            "count": 1,
                            "days": 7,
                            "rate_limits": 0,
                            "oldest": None,
                            "error": "HTTP error during deep clean: unavailable",
                        }
                    ),
                ),
                patch.object(cleanup.asyncio, "sleep", new=AsyncMock()),
            ):
                asyncio.run(cleanup.run_cleanup(bot, guild))
        summary = stats.save_last_run.call_args.args[0]
        self.assertEqual(summary["status"], "warning")
        self.assertEqual(summary["total_deleted"], 1)
        self.assertEqual(stats.update_stats.call_args.args[0]["20"]["status"], "error")
        self.assertTrue(
            any(
                call.kwargs["context"] == "cleanup error report"
                for call in notifications.safe_send_embed.call_args_list
            )
        )


if __name__ == "__main__":
    unittest.main()
