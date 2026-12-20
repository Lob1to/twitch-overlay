from streamkit.twitch.domain.catalog import EventSubSpec, Mapped, broadcaster, register


def convert(e: dict) -> Mapped:
    user = "Anónimo" if e.get("is_anonymous") else e.get("user_name") or "Anónimo"
    return Mapped("gift", user, int(e.get("total", 1)), meta={"tier": e.get("tier", "")})


register(EventSubSpec("channel.subscription.gift", "1", ("channel:read:subscriptions",), broadcaster, convert))
