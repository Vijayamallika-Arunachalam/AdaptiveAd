
import csv
import pickle
from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

# Import custom feature extraction classes
from predictor.feature_transformers import (
    NumberFeatures,
    CategoryFeatures,
    TextFeatures
)

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

dataset_path = BASE_DIR / "predictor" / "dataset" / "demo_ads.csv"
model_path = BASE_DIR / "predictor" / "ad_click_model.pkl"


# Read dataset
with open(dataset_path, "r", encoding="utf-8") as file:
    reader = csv.DictReader(
        line for line in file if line.strip()
    )
    data = list(reader)


# Check dataset
if len(data) < 10:
    raise ValueError("Dataset must contain at least 10 records.")


# Prepare features
X = []
y = []

for row in data:
    X.append([
        int(row["age"]),
        row["device"],
        row["category"],
        row["user_interest"],
        row["time_of_day"],
        int(row["previous_clicks"]),
        row["ad_description"]
    ])

    y.append(int(row["clicked"]))


# Check prediction classes
if len(set(y)) < 2 or min(y.count(0), y.count(1)) < 2:
    raise ValueError(
        "Dataset needs at least two records for each class."
    )


# Numerical, categorical and NLP preprocessing
features = FeatureUnion([

    # Numerical features
    (
        "numbers",
        Pipeline([
            ("extract", NumberFeatures()),
            ("scale", StandardScaler())
        ])
    ),

    # Categorical features
    (
        "categories",
        Pipeline([
            ("extract", CategoryFeatures()),
            ("encode", OneHotEncoder(handle_unknown="ignore"))
        ])
    ),

    # NLP text processing
    (
        "text",
        Pipeline([
            ("extract", TextFeatures()),
            ("tfidf", TfidfVectorizer(
                stop_words="english",
                ngram_range=(1, 2),
                max_features=500
            ))
        ])
    )
])


# Machine Learning algorithm
model = Pipeline([
    ("features", features),
    ("classifier", LogisticRegression(max_iter=1000))
])


# Split dataset
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)


# Train model
model.fit(X_train, y_train)


# Evaluate model
predictions = model.predict(X_test)

accuracy = accuracy_score(y_test, predictions)


# Save trained model
with open(model_path, "wb") as file:
    pickle.dump(model, file)


# Display results
print("ML + NLP model trained successfully!")
print("Dataset records:", len(data))
print("Test Accuracy:", round(accuracy * 100, 2), "%")
print("TF-IDF text processing: Enabled")
print("Logistic Regression: Enabled")
print("Model saved successfully!")
