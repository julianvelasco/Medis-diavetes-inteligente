from datetime import datetime
from typing import Any

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
import joblib
import os


class GlucosePredictor:
    def __init__(self):
        self.model: GradientBoostingRegressor | None = None
        self.scaler = StandardScaler()
        self._feature_names = [
            "lag_1h", "lag_3h", "lag_6h",
            "rolling_mean_3h", "rolling_std_3h",
            "rolling_mean_6h", "rolling_std_6h",
            "hour_of_day", "day_of_week",
            "delta_1h", "delta_3h",
        ]

    def _prepare_features(self, values: list[float], timestamps: list[datetime]) -> np.ndarray | None:
        if len(values) < 6:
            return None

        values_arr = np.array(values)
        hours = np.array([(t.hour + t.minute / 60) for t in timestamps])

        lag_1h = values_arr[-2] if len(values) >= 2 else values_arr[-1]
        lag_3h = values_arr[-4] if len(values) >= 4 else values_arr[-1]
        lag_6h = values_arr[-7] if len(values) >= 7 else values_arr[-1]

        rolling_mean_3h = np.mean(values_arr[-4:])
        rolling_std_3h = np.std(values_arr[-4:]) if len(values_arr[-4:]) > 1 else 0
        rolling_mean_6h = np.mean(values_arr[-7:])
        rolling_std_6h = np.std(values_arr[-7:]) if len(values_arr[-7:]) > 1 else 0

        hour = hours[-1]
        dow = timestamps[-1].weekday()

        delta_1h = values_arr[-1] - lag_1h if len(values) >= 2 else 0
        delta_3h = values_arr[-1] - lag_3h if len(values) >= 4 else 0

        features = np.array([[
            lag_1h, lag_3h, lag_6h,
            rolling_mean_3h, rolling_std_3h,
            rolling_mean_6h, rolling_std_6h,
            hour, dow,
            delta_1h, delta_3h,
        ]])
        return features

    def train(self, X_train: np.ndarray, y_train: np.ndarray):
        X_scaled = self.scaler.fit_transform(X_train)
        self.model = GradientBoostingRegressor(
            n_estimators=100,
            max_depth=4,
            learning_rate=0.1,
            random_state=42,
        )
        self.model.fit(X_scaled, y_train)

    def predict(
        self,
        values: list[float],
        timestamps: list[datetime],
        variance_threshold: float | None = None,
    ) -> dict[str, Any] | None:
        if self.model is None or not values:
            return None

        # Sort data chronologically if needed
        data = sorted(zip(timestamps, values))
        sorted_timestamps, sorted_values = zip(*data)
        sorted_timestamps = list(sorted_timestamps)
        sorted_values = list(sorted_values)

        if variance_threshold is not None:
            if np.var(sorted_values) > variance_threshold:
                return None

        features = self._prepare_features(sorted_values, sorted_timestamps)
        if features is None:
            return None

        features_scaled = self.scaler.transform(features)
        prediction = self.model.predict(features_scaled)[0]

        return {
            "predicted_glucose": round(float(prediction), 1),
            "unit": "mg/dL",
            "confidence": "estimated",
            "model_version": "1.0",
        }

    def save(self, path: str):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        joblib.dump({"model": self.model, "scaler": self.scaler}, path)

    def load(self, path: str):
        if os.path.exists(path):
            data = joblib.load(path)
            self.model = data["model"]
            self.scaler = data["scaler"]