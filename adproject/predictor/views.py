
import json
from django.conf import settings

from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from adproject.core import get_model
from .models import Prediction


# Local Tkinter requests have no browser CSRF cookie.
def desktop_api(view):
    return csrf_exempt(view) if settings.DEBUG else view


def _body(request):
    try:
        data = json.loads(request.body or b"{}")
        return data if isinstance(data, dict) else {}
    except (ValueError, TypeError):
        return {}


# HOME / DASHBOARD
def home(request):
    context = {
        "result": "",
        "details": None,
        "form": {},
        "prediction_id": None,
    }

    if request.method == "POST":
        form = {
            key: request.POST.get(key, "")
            for key in ("age", "time_spent", "previous_clicks")
        }

        context["form"] = form

        try:
            details = get_model().predict(**form)

            record = Prediction.objects.create(
                age=float(form["age"]),
                time_spent=float(form["time_spent"]),
                previous_clicks=int(float(form["previous_clicks"])),
                click_probability=details["click_probability"],
                prediction=details["prediction"],
                factors=details["factors"],
            )

            context["details"] = details
            context["result"] = (
                f"{details['prediction']} "
                f"({details['click_probability']}%)"
            )
            context["prediction_id"] = record.id

        except (ValueError, TypeError) as error:
            context["result"] = (
                f"Please enter valid details. ({error})"
            )

    return render(request, "predictor/index.html", context)


# PREDICTION HISTORY
def history(request):
    records = Prediction.objects.order_by("-created_at")

    return render(request, "predictor/history.html", {
        "predictions": records,
    })


# ANALYTICS DASHBOARD
def analytics(request):
    records = Prediction.objects.all()

    total = records.count()

    likely = records.filter(
        prediction="Likely to Click"
    ).count()

    unlikely = records.filter(
        prediction="Unlikely to Click"
    ).count()

    feedback_count = records.filter(
        clicked__isnull=False
    ).count()

    category_data = list(
        records.values("prediction").annotate(
            total=Count("id")
        ).order_by("prediction")
    )

    model = get_model()

    return render(request, "predictor/analytics.html", {
        "total": total,
        "likely": likely,
        "unlikely": unlikely,
        "feedback_count": feedback_count,
        "category_data": json.dumps(category_data),
        "metrics": model.metrics(),
        "initial_metrics": model.initial_metrics,
        "model_updates": model.updates,
    })


# MODEL METRICS API
@require_GET
def metrics(request):
    model = get_model()

    return JsonResponse({
        "initial": model.initial_metrics,
        "current": model.metrics(),
        "feedback_samples_learned": model.updates,
    })


# PREDICTION API
@desktop_api
@require_POST
def predict(request):
    data = _body(request)

    try:
        details = get_model().predict(
            data.get("age"),
            data.get("time_spent"),
            data.get("previous_clicks"),
        )

        record = Prediction.objects.create(
            age=float(data["age"]),
            time_spent=float(data["time_spent"]),
            previous_clicks=int(float(data["previous_clicks"])),
            click_probability=details["click_probability"],
            prediction=details["prediction"],
            factors=details["factors"],
        )

        details["prediction_id"] = record.id

        return JsonResponse(details)

    except (ValueError, TypeError, KeyError) as error:
        return JsonResponse({
            "error": str(error)
        }, status=400)


# USER FEEDBACK AND ADAPTIVE LEARNING
@desktop_api
@require_POST
def feedback(request):
    data = _body(request)

    if not isinstance(data.get("clicked"), bool):
        return JsonResponse({
            "error": "'clicked' must be true or false"
        }, status=400)

    try:
        prediction_id = data.get("prediction_id")

        if prediction_id:
            record = Prediction.objects.get(id=prediction_id)
        else:
            record = Prediction.objects.filter(
                age=float(data["age"]),
                time_spent=float(data["time_spent"]),
                previous_clicks=int(float(data["previous_clicks"]))
            ).order_by("-created_at").first()

        if record is None:
            return JsonResponse({
                "error": "Prediction record not found"
            }, status=404)

        count = get_model().learn(
            record.age,
            record.time_spent,
            record.previous_clicks,
            data["clicked"]
        )

        record.clicked = data["clicked"]
        record.save(update_fields=["clicked"])

        return JsonResponse({
            "feedback_samples_learned": count
        })

    except Prediction.DoesNotExist:
        return JsonResponse({
            "error": "Prediction record not found"
        }, status=404)

    except (ValueError, TypeError, KeyError) as error:
        return JsonResponse({
            "error": str(error)
        }, status=400)


# MODEL DRIFT DEMONSTRATION API
@desktop_api
@require_POST
def drift_demo(request):
    return JsonResponse(get_model().drift_demo())

