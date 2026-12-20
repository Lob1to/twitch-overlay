from streamkit.goals.domain.metrics import Metric, register_metric


def _subs(e) -> int:
    # `gift_received` no cuenta: ya se contó con el evento `gift` del que regala (evita duplicar).
    if e.kind in ("subscribe", "resub"):
        return 1
    if e.kind == "gift":
        return e.amount
    return 0


register_metric(Metric("subs", "Suscripciones", "subs", _subs))
