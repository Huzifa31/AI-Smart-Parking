"""
Demo AI prediction module.

This module trains a Random Forest Regression model using generated example
occupancy records. Replace this demo data with real campus records when you
collect them. Predictions are estimates, not guaranteed parking spaces.
"""
import numpy as np
from sklearn.ensemble import RandomForestRegressor

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def build_demo_model():
    rng = np.random.default_rng(42)
    X, y = [], []

    # Create illustrative historical records for several weeks.
    for _week in range(20):
        for day_index in range(7):
            for hour in range(7, 21):
                weekend = 1 if day_index >= 5 else 0

                # Example campus pattern: busy mornings, quieter lunch,
                # busy afternoon, quieter weekends.
                morning_peak = 25 * np.exp(-((hour - 10) / 2.2) ** 2)
                afternoon_peak = 20 * np.exp(-((hour - 15) / 2.5) ** 2)
                base = 8 if weekend else 28
                occupied = base + morning_peak + afternoon_peak
                if day_index == 4:  # Friday is a little quieter in this demo
                    occupied -= 6
                occupied += rng.normal(0, 3.0)
                occupied = int(np.clip(occupied, 0, 30))

                X.append([day_index, hour, weekend])
                y.append(occupied)

    model = RandomForestRegressor(n_estimators=120, random_state=42)
    model.fit(np.array(X), np.array(y))
    return model


MODEL = build_demo_model()


def predict_occupancy(day, hour, capacity=30):
    if day not in DAYS:
        day = "Monday"
    day_index = DAYS.index(day)
    weekend = 1 if day_index >= 5 else 0
    predicted_occupied = int(round(float(
        MODEL.predict(np.array([[day_index, hour, weekend]]))[0]
    )))
    predicted_occupied = max(0, min(capacity, predicted_occupied))
    predicted_available = capacity - predicted_occupied

    return {
        "occupied": predicted_occupied,
        "available": predicted_available,
        "capacity": capacity,
        "percentage": round((predicted_occupied / capacity) * 100) if capacity else 0,
        "day": day,
        "hour": hour
    }


def get_hourly_trends():
    # Illustrative chart values from the trained demo model.
    values = []
    for hour in range(7, 21):
        result = predict_occupancy("Monday", hour, capacity=30)
        values.append({"hour": f"{hour}:00", "occupied": result["occupied"]})
    return values
