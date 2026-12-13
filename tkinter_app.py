"""AdaptiveAd desktop frontend (Tkinter) – talks to the Django backend.

1) Terminal 1 (inside the folder with manage.py):  python manage.py runserver
2) Terminal 2:                                      python tkinter_app.py
"""
import json
import threading
import tkinter as tk
import urllib.error
import urllib.request
from tkinter import messagebox, ttk

API = "http://127.0.0.1:8000/api/"
GREEN, RED, BRAND = "#16a34a", "#dc2626", "#4f46e5"


def call(path, body=None):
    """Call the Django API; raise RuntimeError with a readable message."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, headers={"Content-Type": "application/json"},
                                 method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            raise RuntimeError(json.load(e).get("error", "Request failed"))
        except ValueError:
            raise RuntimeError(f"Server error {e.code}")
    except urllib.error.URLError:
        raise RuntimeError("Cannot reach the backend.\nStart it with:  python manage.py runserver")


class App:
    def __init__(self, root):
        self.root, self.last = root, None
        root.title("AdaptiveAd – Online Advertisement Click Prediction")
        root.geometry("860x620")

        tk.Label(root, text="AdaptiveAd", font=("Segoe UI", 18, "bold"), bg=BRAND, fg="white",
                 anchor="w", padx=16, pady=6).pack(fill="x")
        tk.Label(root, text="Privacy-aware, explainable and adaptive click prediction (no name or ID used)",
                 bg=BRAND, fg="#e0e7ff", anchor="w", padx=16, pady=2).pack(fill="x")

        body = ttk.Frame(root, padding=12)
        body.pack(fill="both", expand=True)

        form = ttk.LabelFrame(body, text="1. User details", padding=10)
        form.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.vars = {}
        for i, (key, label, default) in enumerate([("age", "Age", "25"),
                                                   ("time_spent", "Time spent on site (min)", "12"),
                                                   ("previous_clicks", "Previous ad clicks", "2")]):
            ttk.Label(form, text=label).grid(row=i, column=0, sticky="w", pady=6)
            v = tk.StringVar(value=default)
            ttk.Entry(form, textvariable=v, width=10).grid(row=i, column=1, padx=8, pady=6)
            self.vars[key] = v
        ttk.Button(form, text="Predict click", command=self.predict).grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(12, 0))

        res = ttk.LabelFrame(body, text="2. Prediction", padding=10)
        res.grid(row=0, column=1, sticky="nsew")
        self.prob = tk.Label(res, text="–", font=("Segoe UI", 32, "bold"))
        self.prob.pack()
        ttk.Label(res, text="estimated click probability").pack()
        self.meter = ttk.Progressbar(res, length=280, maximum=100)
        self.meter.pack(pady=8)
        self.badge = tk.Label(res, text="", font=("Segoe UI", 12, "bold"), padx=14, pady=4)
        self.badge.pack(pady=4)
        ttk.Label(res, text="Did the user actually click? Teach the model:").pack(pady=(10, 4))
        fb = ttk.Frame(res)
        fb.pack()
        ttk.Button(fb, text="✔ Clicked", command=lambda: self.feedback(True)).pack(side="left", padx=4)
        ttk.Button(fb, text="✘ Did not click", command=lambda: self.feedback(False)).pack(side="left", padx=4)

        why = ttk.LabelFrame(body, text="3. Why? (Explainable AI) – right = raises click chance, left = lowers",
                             padding=8)
        why.grid(row=1, column=0, columnspan=2, sticky="ew", pady=10)
        self.canvas = tk.Canvas(why, width=780, height=3 * 28 + 6, bg="white", highlightthickness=0)
        self.canvas.pack()

        foot = ttk.LabelFrame(body, text="4. Model health & adaptive update", padding=8)
        foot.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.health = ttk.Label(foot, text="")
        self.health.pack(side="left")
        ttk.Button(foot, text="Run drift simulation", command=self.drift).pack(side="right")
        self.drift_lbl = ttk.Label(body, text="", wraplength=800)
        self.drift_lbl.grid(row=3, column=0, columnspan=2, sticky="w", pady=4)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        self.refresh_metrics()

    def record(self):
        try:
            return {k: float(v.get()) for k, v in self.vars.items()}
        except ValueError:
            messagebox.showerror("AdaptiveAd", "Please enter numbers in all three fields.")

    def safe(self, path, body=None):
        try:
            return call(path, body)
        except RuntimeError as e:
            messagebox.showerror("AdaptiveAd", str(e))

    def refresh_metrics(self):
        m = self.safe("metrics")
        if m:
            c = m["current"]
            self.health.config(text=f"Accuracy {c['accuracy']*100:.1f}%  |  AUC {c['auc']:.3f}  |  "
                                    f"Feedback learned: {m['feedback_samples_learned']}")

    def show(self, r):
        p, good = r["click_probability"], r["prediction"].startswith("Likely")
        self.prob.config(text=f"{p:.1f}%", fg=GREEN if good else RED)
        self.meter["value"] = p
        self.badge.config(text=r["prediction"], bg="#dcfce7" if good else "#fee2e2",
                          fg="#166534" if good else "#991b1b")
        c = self.canvas
        c.delete("all")
        mid, half = 520, 150
        biggest = max(abs(f["impact"]) for f in r["factors"]) or 1
        for i, f in enumerate(r["factors"]):
            y = i * 28 + 4
            c.create_text(8, y + 10, anchor="w", text=f"{f['feature']}: {f['value']:g}", font=("Segoe UI", 10))
            w = abs(f["impact"]) / biggest * half
            x0, x1 = (mid, mid + w) if f["impact"] >= 0 else (mid - w, mid)
            c.create_rectangle(x0, y + 4, x1, y + 16, fill=GREEN if f["impact"] >= 0 else RED, width=0)
            c.create_text(mid + half + 15, y + 10, anchor="w", text=f"{f['share']}%", font=("Segoe UI", 10))
        c.create_line(mid, 0, mid, 3 * 28 + 6, fill="#9ca3af")

    def predict(self):
        rec = self.record()
        if rec:
            r = self.safe("predict", rec)
            if r:
                self.last = r["prediction_id"]
                self.show(r)

    def feedback(self, clicked):
        if not self.last:
            messagebox.showinfo("AdaptiveAd", "Run a prediction first.")
            return
        if self.safe("feedback", {"prediction_id": self.last, "clicked": clicked}):
            self.last = None
            self.badge.config(text="Feedback saved")
            self.refresh_metrics()

    def drift(self):
        self.drift_lbl.config(text="Running drift simulation…")

        def work():
            try:
                d, err = call("drift-demo", {}), None
            except RuntimeError as e:
                d, err = None, str(e)
            self.root.after(0, lambda: self.drift_done(d, err))

        threading.Thread(target=work, daemon=True).start()

    def drift_done(self, d, err):
        if err:
            self.drift_lbl.config(text=err)
            return
        b, a = d["before"], d["after"]
        self.drift_lbl.config(
            text=f"User behaviour changed → before adapting: accuracy {b['accuracy']*100:.1f}%, AUC {b['auc']:.3f}  |  "
                 f"after adapting: accuracy {a['accuracy']*100:.1f}%, AUC {a['auc']:.3f} "
                 f"(learned from {d['stream_samples']} new events)")


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
