from django.db import models


class WidgetRecord(models.Model):
    id = models.CharField(primary_key=True, max_length=24)
    type = models.CharField(max_length=40)
    name = models.CharField(max_length=60)
    x = models.FloatField(default=0)
    y = models.FloatField(default=0)
    scale = models.FloatField(default=1)
    z_index = models.IntegerField(default=0)
    visible = models.BooleanField(default=True)
    config = models.JSONField(default=dict)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["z_index", "id"]

    def __str__(self) -> str:
        return f"{self.name} ({self.type})"
