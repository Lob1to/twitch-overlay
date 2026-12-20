from streamkit.goals.domain.metrics import Metric, register_metric

register_metric(Metric("bits", "Bits", "bits", lambda e: e.amount if e.kind == "cheer" else 0))
