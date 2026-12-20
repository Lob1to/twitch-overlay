from streamkit.twitch.domain.catalog import EventSubSpec, Mapped, broadcaster, register


def convert(e: dict) -> Mapped:
    text = (e.get("message") or {}).get("text", "")
    return Mapped("resub", e.get("user_name", ""), int(e.get("cumulative_months", 0)), text,
                  {"tier": e.get("tier", ""), "streak": e.get("streak_months")})


register(EventSubSpec("channel.subscription.message", "1", ("channel:read:subscriptions",), broadcaster, convert))
