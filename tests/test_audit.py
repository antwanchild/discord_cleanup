from copy import deepcopy
from types import SimpleNamespace

from audit import build_channel_coverage
from tests.support import isolated_module_import
from tests import test_cleanup


def test_coverage_uses_effective_cleanup_rules_and_current_inventory():
    category = SimpleNamespace(id=10, name="Builds")
    empty = SimpleNamespace(id=11, name="Empty")
    other = SimpleNamespace(id=12, name="Builds")
    channels = [
        SimpleNamespace(id=i, name=f"channel-{i}", category=parent)
        for i, parent in [
            (20, category),
            (21, category),
            (22, category),
            (23, other),
            (24, other),
            (25, None),
        ]
    ]
    category.text_channels = channels[:3]
    raw = [
        {"id": 10, "type": "category", "days": 7},
        {"id": 21, "days": 3},
        {"id": 22, "exclude": True},
        {"id": 23, "days": 5},
        {"id": 999, "days": 7},  # Missing configured targets aren't visible.
    ]
    before = deepcopy(raw)
    lookup = {ch.id: ch for ch in [category, empty, other, *channels]}
    guild = SimpleNamespace(
        categories=[category, empty, other],
        text_channels=channels,
        get_channel=lookup.get,
    )
    config, stats, utils, discord = test_cleanup.BuildChannelMapTests()._cleanup_stubs(
        raw
    )
    with isolated_module_import(
        "cleanup",
        {"config": config, "stats": stats, "utils": utils, "discord": discord},
    ) as cleanup:
        summary, groups = build_channel_coverage(
            guild, raw, cleanup.build_channel_map(guild)
        )
        assert summary == {"watched": 3, "excluded": 1, "unwatched": 2}
        assert len(groups) == 4  # Duplicate category names stay separate.
        assert groups[1]["channels"] == []
        inherited, override, excluded = groups[0]["channels"]
        assert (inherited["days"], inherited["source"]) == (
            7,
            "Inherited from category",
        )
        assert (override["days"], override["source"]) == (3, "Direct configuration")
        assert excluded["status"] == "excluded"
        assert groups[2]["unwatched"] == 1  # Partially covered category.
        assert groups[3]["name"] == "Uncategorized"
        channels.append(SimpleNamespace(id=26, name="new-channel", category=None))
        summary, _ = build_channel_coverage(
            guild, raw, cleanup.build_channel_map(guild)
        )
        assert summary["unwatched"] == 3
    assert raw == before


def test_empty_inventory():
    assert build_channel_coverage(
        SimpleNamespace(categories=[], text_channels=[]), [], {}
    ) == ({"watched": 0, "excluded": 0, "unwatched": 0}, [])
