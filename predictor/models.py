
from django.db import models
from django.utils import timezone

class Prediction(models.Model):
    prediction_result = models.CharField(
        max_length=50, null=True, blank=True
    )

    click_probability = models.FloatField(
        null=True, blank=True
    )

    age = models.IntegerField(default=0)
    user_interest = models.CharField(max_length=100, default="Unknown")
    device = models.CharField(max_length=50, default="Unknown")
    category = models.CharField(max_length=100, default="General")
    time_of_day = models.CharField(max_length=50, default="Unknown")
    previous_clicks = models.IntegerField(default=0)
    ad_description = models.TextField(default="No description")

    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.category
