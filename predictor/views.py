
import csv
import pickle
from pathlib import Path
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import io
import base64

from django.http import HttpResponse
from django.db.models import Count
from django.shortcuts import render
from django.contrib import messages

from .models import Prediction


# HOME / DASHBOARD
def home(request):

    prediction_result = None
    probability = None

    if request.method == "POST":
        try:
            age = int(request.POST.get("age"))
            user_interest = request.POST.get("user_interest")
            device = request.POST.get("device")
            category = request.POST.get("category")
            time_of_day = request.POST.get("time_of_day")
            previous_clicks = int(request.POST.get("previous_clicks"))
            ad_description = request.POST.get("ad_description")

            # Load trained ML + NLP model
            model_path = Path(__file__).resolve().parent / "ad_click_model.pkl"

            with open(model_path, "rb") as file:
                model = pickle.load(file)

            # Prepare user input
            user_data = [[
                age,
                device,
                category,
                user_interest,
                time_of_day,
                previous_clicks,
                ad_description
            ]]

            # Generate prediction
            prediction = model.predict(user_data)[0]

            probability = model.predict_proba(user_data)[0][1] * 100

            if prediction == 1:
                prediction_result = "Likely to Click"
            else:
                prediction_result = "Unlikely to Click"

            # Save prediction
            Prediction.objects.create(
                age=age,
                user_interest=user_interest,
                device=device,
                category=category,
                time_of_day=time_of_day,
                previous_clicks=previous_clicks,
                ad_description=ad_description,
                prediction_result=prediction_result,
                click_probability=probability
            )

            messages.success(
                request,
                "Prediction saved successfully!"
            )

        except Exception as error:
            messages.error(
                request,
                f"Prediction error: {error}"
            )

    # Dashboard Statistics
    total_predictions = Prediction.objects.count()

    likely_clicks = Prediction.objects.filter(
        prediction_result="Likely to Click"
    ).count()

    unlikely_clicks = Prediction.objects.filter(
        prediction_result="Unlikely to Click"
    ).count()

    return render(request, "index.html", {
        "prediction_result": prediction_result,
        "probability": probability,
        "total_predictions": total_predictions,
        "likely_clicks": likely_clicks,
        "unlikely_clicks": unlikely_clicks
    })


# PREDICTION HISTORY
def prediction_history(request):

    predictions = Prediction.objects.all().order_by('-created_at')

    return render(request, 'history.html', {
        'predictions': predictions
    })


# ANALYTICS DASHBOARD WITH MATPLOTLIB
def analytics(request):

    total_predictions = Prediction.objects.count()

    likely_clicks = Prediction.objects.filter(
        prediction_result="Likely to Click"
    ).count()

    unlikely_clicks = Prediction.objects.filter(
        prediction_result="Unlikely to Click"
    ).count()

    category_data = (
        Prediction.objects
        .values('category')
        .annotate(total=Count('id'))
        .order_by('-total')
    )

    # Create Matplotlib chart
    buffer = io.BytesIO()

    fig, ax = plt.subplots(figsize=(8, 4))

    ax.bar(
        ["Likely to Click", "Unlikely to Click"],
        [likely_clicks, unlikely_clicks]
    )

    ax.set_title("Advertisement Click Prediction Analysis")
    ax.set_ylabel("Number of Predictions")
    ax.set_xlabel("Prediction Result")

    fig.tight_layout()

    fig.savefig(
        buffer,
        format="png",
        dpi=100,
        bbox_inches="tight"
    )

    buffer.seek(0)

    chart = base64.b64encode(
        buffer.getvalue()
    ).decode("utf-8")

    plt.close(fig)
    buffer.close()

    return render(request, 'analytics.html', {
        'total_predictions': total_predictions,
        'likely_clicks': likely_clicks,
        'unlikely_clicks': unlikely_clicks,
        'category_data': category_data,
        'chart': chart
    })


# EXPORT PREDICTIONS TO CSV
def export_predictions(request):

    predictions = Prediction.objects.all().order_by('-created_at')

    response = HttpResponse(content_type='text/csv')

    response['Content-Disposition'] = (
        'attachment; filename="adaptivead_predictions.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        'Age',
        'Interest',
        'Device',
        'Category',
        'Time',
        'Previous Clicks',
        'Prediction Result',
        'Click Probability',
        'Description',
        'Saved Date'
    ])

    for item in predictions:

        writer.writerow([
            item.age,
            item.user_interest,
            item.device,
            item.category,
            item.time_of_day,
            item.previous_clicks,
            item.prediction_result,
            item.click_probability,
            item.ad_description,
            item.created_at
        ])

    return response
