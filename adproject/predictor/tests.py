from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import TestCase
from .models import Prediction


class DashboardTests(TestCase):
    sample = dict(age=25, time_spent=12, previous_clicks=2)

    def test_dashboard(self):
        response = self.client.post("/", self.sample)
        self.assertContains(response, Prediction.objects.get().prediction)
        for path in ("/history/", "/analytics/", "/api/metrics"):
            self.assertEqual(self.client.get(path).status_code, 200)

    def test_fractional_clicks(self):
        response = self.client.post("/api/predict", dict(self.sample, previous_clicks=2.5),
                                    content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Prediction.objects.exists())

    @patch("adproject.core._model", None)
    def test_feedback_targets_original_prediction(self):
        def post(path, data):
            return self.client.post("/api/" + path, data, content_type="application/json").json()

        first = post("predict", self.sample)["prediction_id"]
        post("predict", self.sample)
        with TemporaryDirectory() as folder, patch("adproject.core.LOG_FILE", Path(folder) / "log.csv"):
            result = post("feedback", dict(prediction_id=first, clicked=True))
        self.assertEqual(result["feedback_samples_learned"], 1)
        self.assertEqual(Prediction.objects.get(clicked=True).pk, first)
        self.assertEqual(Prediction.objects.count(), 2)
