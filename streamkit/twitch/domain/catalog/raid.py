from streamkit.twitch.domain.catalog import EventSubSpec, Mapped, register


def condition(user_id: str) -> dict[str, str]:
    return {"to_broadcaster_user_id": user_id}


def convert(e: dict) -> Mapped:
    return Mapped("raid", e.get("from_broadcaster_user_name", ""), int(e.get("viewers", 0)))


register(EventSubSpec("channel.raid", "1", (), condition, convert))
