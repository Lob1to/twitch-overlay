from django.db import models


class GoalRecord(models.Model):
    id = models.CharField(primary_key=True, max_length=24)
    name = models.CharField(max_length=60)
    metric = models.CharField(max_length=40)
    current = models.BigIntegerField(default=0)
    target = models.BigIntegerField(default=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self) -> str:
        return f"{self.name}: {self.current}/{self.target}"
