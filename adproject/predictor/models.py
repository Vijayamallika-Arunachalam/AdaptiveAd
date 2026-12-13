
from django.db import models


class Prediction(models.Model):
    age = models.FloatField()
    time_spent = models.FloatField()
    previous_clicks = models.IntegerField()

    click_probability = models.FloatField()
    prediction = models.CharField(max_length=30)
    factors = models.JSONField(default=list)

    clicked = models.BooleanField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.prediction} - {self.created_at}"
