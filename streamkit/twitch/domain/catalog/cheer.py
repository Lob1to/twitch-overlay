from streamkit.twitch.domain.catalog import EventSubSpec, Mapped, broadcaster, register


def convert(e: dict) -> Mapped:
    user = "Anónimo" if e.get("is_anonymous") else e.get("user_name") or "Anónimo"
    return Mapped("cheer", user, int(e.get("bits", 0)), e.get("message", ""))


register(EventSubSpec("channel.cheer", "1", ("bits:read",), broadcaster, convert))
