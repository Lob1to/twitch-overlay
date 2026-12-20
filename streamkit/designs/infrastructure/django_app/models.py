from django.db import models


class DesignRecord(models.Model):
    id = models.CharField(primary_key=True, max_length=24)
    name = models.CharField(max_length=60)
    document = models.JSONField(default=dict)      # ajustes + capas (ver Design.document)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "id"]

    def __str__(self) -> str:
        return self.name
