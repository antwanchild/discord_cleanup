"""Read-only channel coverage derived from the effective cleanup map."""


def build_channel_coverage(guild, raw_channels, channel_map):
    """Group visible text channels by category, preserving Discord's order."""
    explicit_ids = {ch["id"] for ch in raw_channels if ch.get("type") != "category"}
    excluded_ids = {ch["id"] for ch in raw_channels if ch.get("exclude", False)}
    summary = {"watched": 0, "excluded": 0, "unwatched": 0}
    groups = {
        category.id: {"name": category.name, "channels": [], "unwatched": 0}
        for category in guild.categories
    }
    for channel in guild.text_channels:
        category = channel.category
        key = category.id if category else None
        if key not in groups:
            groups[key] = {
                "name": category.name if category else "Uncategorized",
                "channels": [],
                "unwatched": 0,
            }
        mapped = channel_map.get(channel.id)
        # The effective map is authoritative about which channels cleanup targets.
        status = (
            "watched"
            if mapped is not None
            else "excluded" if channel.id in excluded_ids else "unwatched"
        )
        summary[status] += 1
        group = groups[key]
        if status == "unwatched":
            group["unwatched"] += 1
        group["channels"].append(
            {
                "id": channel.id,
                "name": channel.name,
                "status": status,
                "days": mapped["days"] if mapped is not None else None,
                "source": (
                    (
                        "Direct configuration"
                        if channel.id in explicit_ids
                        else "Inherited from category"
                    )
                    if status == "watched"
                    else "—"
                ),
            }
        )
    return summary, list(groups.values())
