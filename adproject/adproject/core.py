"""AdaptiveAd core: privacy-aware features, lightweight click model,
explanations and adaptive (online) learning.

Inputs stay minimal: age, time spent on site, previous ad clicks.
No name or ID is used or stored.
"""
import copy
import csv
import threading
from django.conf import settings

import numpy as np
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import accuracy_score, roc_auc_score

LABELS = {
    "age": "Age",
    "time_spent": "Time spent on site (min)",
    "previous_clicks": "Previous ad clicks",
}
# Feedback log (privacy-aware: age group + counts only).
LOG_FILE = settings.DATA_DIR / "ad_click_dataset.csv"
_LOG_LOCK = threading.Lock()


def age_group(age):
    for limit, name in [(18, "under 18"), (25, "18-24"), (35, "25-34"), (45, "35-44"), (55, "45-54")]:
        if age < limit:
            return name
    return "55+"


def clean(age, time_spent, previous_clicks):
    """Validate the three inputs and return them as floats."""
    try:
        a, t, p = float(age), float(time_spent), float(previous_clicks)
    except (TypeError, ValueError):
        raise ValueError("age, time_spent and previous_clicks must be numbers")
    if not 5 <= a <= 100:
        raise ValueError("age must be between 5 and 100")
    if not 0 <= t <= 600:
        raise ValueError("time_spent must be between 0 and 600 minutes")
    if not 0 <= p <= 1000 or not p.is_integer():
        raise ValueError("previous_clicks must be a whole number between 0 and 1000")
    return a, t, p


def encode(raw):
    """Scale raw [age, time, clicks] rows to comparable ranges (with caps)."""
    r = np.asarray(raw, dtype=float)
    return np.column_stack([
        (r[:, 0] - 35) / 15,
        (np.minimum(r[:, 1], 60) - 10) / 10,
        (np.minimum(r[:, 2], 20) - 2) / 3,
    ])


def generate_data(n, seed=0, drift=False):
    """Synthetic training data. drift=True simulates changed user behaviour."""
    rng = np.random.default_rng(seed)
    raw = np.column_stack([
        rng.integers(13, 71, n),
        np.clip(rng.gamma(2, 5, n), 0, 60),
        np.minimum(rng.poisson(2.5, n), 20),
    ])
    w, b = ([-0.35, 0.9, 1.1], -0.6) if not drift else ([0.6, 0.2, 1.9], -1.1)
    prob = 1 / (1 + np.exp(-(b + encode(raw) @ np.array(w))))
    return raw, (rng.random(n) < prob).astype(int)


class ClickModel:
    def __init__(self, seed=42):
        self._lock = threading.Lock()
        self.clf = SGDClassifier(loss="log_loss", alpha=1e-4, learning_rate="constant",
                                 eta0=0.02, max_iter=60, tol=None, random_state=seed)
        raw, y = generate_data(6000, seed)
        X = encode(raw)
        self.clf.fit(X, y)
        self.mean_x = X.mean(axis=0)
        self.test = generate_data(2000, seed + 1)
        self.updates = 0
        self.initial_metrics = self.metrics()

    def metrics(self, data=None, clf=None):
        raw, y = data or self.test
        clf = clf or self.clf
        prob = clf.predict_proba(encode(raw))[:, 1]
        return {"accuracy": round(float(accuracy_score(y, prob >= 0.5)), 4),
                "auc": round(float(roc_auc_score(y, prob)), 4), "samples": int(len(y))}

    def predict(self, age, time_spent, previous_clicks):
        a, t, p = clean(age, time_spent, previous_clicks)
        x = encode([[a, t, p]])[0]
        with self._lock:
            prob = float(self.clf.predict_proba(x.reshape(1, -1))[0, 1])
            coef = self.clf.coef_[0].copy()
        impact = coef * (x - self.mean_x)           # effect vs. an average visitor
        total = float(np.abs(impact).sum()) or 1.0
        factors = [{"feature": LABELS[k], "value": v, "impact": round(float(i), 4),
                    "share": round(100 * abs(float(i)) / total, 1),
                    "direction": "increases" if i >= 0 else "decreases"}
                   for k, v, i in zip(LABELS, (a, t, p), impact)]
        factors.sort(key=lambda f: abs(f["impact"]), reverse=True)
        return {"click_probability": round(prob * 100, 2),
                "prediction": "Likely to Click" if prob >= 0.5 else "Unlikely to Click",
                "age_group": age_group(a), "factors": factors}

    def learn(self, age, time_spent, previous_clicks, clicked):
        """Adaptive update from real feedback, and log it (no name/ID)."""
        a, t, p = clean(age, time_spent, previous_clicks)
        with self._lock:
            self.clf.partial_fit(encode([[a, t, p]]), [int(clicked)])
            self.updates += 1
            n = self.updates
        with _LOG_LOCK:
            new = not LOG_FILE.exists()
            with open(LOG_FILE, "a", newline="") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["age_group", "time_spent", "previous_clicks", "clicked"])
                w.writerow([age_group(a), t, p, int(clicked)])
        return n

    def drift_demo(self, seed=7):
        """Users' behaviour changes; compare the model before vs after adapting."""
        s_raw, s_y = generate_data(3000, seed, drift=True)
        test = generate_data(1500, seed + 1, drift=True)
        with self._lock:
            before_clf = copy.deepcopy(self.clf)
        before = self.metrics(test, before_clf)
        after_clf = copy.deepcopy(before_clf)
        for i in range(0, len(s_y), 100):
            after_clf.partial_fit(encode(s_raw[i:i + 100]), s_y[i:i + 100])
        return {"before": before, "after": self.metrics(test, after_clf), "stream_samples": len(s_y)}


_model = None
_model_lock = threading.Lock()


def get_model():
    """Train once, on first use."""
    global _model
    with _model_lock:
        if _model is None:
            _model = ClickModel()
        return _model

