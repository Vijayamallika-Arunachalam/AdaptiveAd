import csv

file_path = "predictor/dataset/demo_ads.csv"

with open(file_path, "r", newline="", encoding="utf-8") as file:
    reader = csv.DictReader(line for line in file if line.strip())

    print("Dataset Columns:", reader.fieldnames)

    rows = list(reader)

    print("Total Records:", len(rows))
    print("\nFirst 5 Records:")

    for row in rows[:5]:
        print(row)