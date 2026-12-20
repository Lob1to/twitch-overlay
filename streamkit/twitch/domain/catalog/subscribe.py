from streamkit.twitch.domain.catalog import EventSubSpec, Mapped, broadcaster, register


def convert(e: dict) -> Mapped:
    # Si la sub es un regalo, el evento `gift` de quien regala ya sumó a las metas: aquí solo es "recibida".
    kind = "gift_received" if e.get("is_gift") else "subscribe"
    return Mapped(kind, e.get("user_name", ""), meta={"tier": e.get("tier", "")})


register(EventSubSpec("channel.subscribe", "1", ("channel:read:subscriptions",), broadcaster, convert))
