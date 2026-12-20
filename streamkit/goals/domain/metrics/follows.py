from streamkit.goals.domain.metrics import Metric, register_metric

register_metric(Metric("follows", "Follows", "follows", lambda e: 1 if e.kind == "follow" else 0))
