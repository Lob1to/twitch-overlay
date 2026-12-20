from streamkit.twitch.domain.catalog import EventSubSpec, Mapped, register


def condition(user_id: str) -> dict[str, str]:
    # La v2 exige un moderador; el propio dueño del canal sirve.
    return {"broadcaster_user_id": user_id, "moderator_user_id": user_id}


def convert(e: dict) -> Mapped:
    return Mapped("follow", e.get("user_name", ""))


register(EventSubSpec("channel.follow", "2", ("moderator:read:followers",), condition, convert))
