import pytest
from datetime import datetime, timedelta
import numpy as np

from app.api.v1.endpoints.ml_predictions import _create_training_data, _analyze_patterns, _calculate_tir
from app.services.ai.glucose_predictor import GlucosePredictor


class TestGlucosePredictor:
    def test_prepare_features_insufficient_data(self):
        predictor = GlucosePredictor()
        features = predictor._prepare_features([100, 101], [datetime.now(), datetime.now()])
        assert features is None

    def test_prepare_features_sufficient_data(self):
        predictor = GlucosePredictor()
        now = datetime.now()
        values = [90, 95, 100, 105, 110, 115, 120]
        timestamps = [now - timedelta(hours=i) for i in range(7)]
        features = predictor._prepare_features(values, timestamps)
        assert features is not None
        assert features.shape == (1, 11)

    def test_predict_no_model(self):
        predictor = GlucosePredictor()
        now = datetime.now()
        values = [90, 95, 100, 105, 110, 115]
        timestamps = [now - timedelta(hours=i) for i in range(6)]
        result = predictor.predict(values, timestamps)
        assert result is None

    def test_predict_with_model(self):
        predictor = GlucosePredictor()
        now = datetime.now()
        values = [90, 95, 100, 105, 110, 115, 120, 125, 130, 135, 140, 145, 150, 155, 160]
        timestamps = [now - timedelta(hours=i) for i in range(15)]

        X, y = _create_training_data(values, timestamps)
        predictor.train(X, y)

        result = predictor.predict(values, timestamps)
        assert result is not None
        assert "predicted_glucose" in result
        assert "unit" in result
        assert result["unit"] == "mg/dL"

    def test_predict_glucose_rising_trend(self):
        """Verifica que el predictor identifique una tendencia ascendente."""
        predictor = GlucosePredictor()
        now = datetime.now()
        
        # Simulamos una tendencia ascendente constante (de pasado a presente)
        # Los índices bajos son los más recientes (T=0, T-1, T-2...)
        values = list(range(100, 200, 2))
        values.reverse()
        timestamps = [now - timedelta(minutes=15*i) for i in range(len(values))]

        # Entrenamos el modelo con este patrón
        X, y = _create_training_data(values, timestamps)
        predictor.train(X, y)

        # Predecimos el siguiente valor
        result = predictor.predict(values[:20], timestamps[:20])
        
        assert result is not None
        # Dada la tendencia (198 es el más reciente), esperamos que la predicción sea alta
        assert result["predicted_glucose"] > 180

    def test_predict_high_variance_noise(self):
        """Verifica que el predictor ignore datos con varianza excesiva (ruido)."""
        predictor = GlucosePredictor()
        now = datetime.now()
        
        # Simulamos datos con ruido extremo (oscilaciones no fisiológicas)
        # Ejemplo: Saltos de 40 a 300 mg/dL en periodos de 5 minutos
        values = [40, 300, 55, 290, 60, 310, 45, 280, 70, 305]
        timestamps = [now - timedelta(minutes=5*i) for i in range(len(values))]

        # Intentamos predecir. Con un umbral por defecto (ej. 2000), esto debe ser filtrado.
        result = predictor.predict(values, timestamps, variance_threshold=2000)
        
        assert result is None


class TestHelperFunctions:
    def test_create_training_data_insufficient(self):
        X, y = _create_training_data([100], [datetime.now()])
        assert len(X) == 0 and len(y) == 0

    def test_create_training_data_sufficient(self):
        now = datetime.now()
        values = [90, 95, 100, 105, 110, 115, 120, 125, 130]
        timestamps = [now - timedelta(hours=i) for i in range(9)]
        X, y = _create_training_data(values, timestamps)
        assert X.shape[1] == 11
        assert len(y) > 0

    def test_calculate_tir(self):
        values = [60, 100, 150, 180, 200, 250]
        tir = _calculate_tir(values)
        assert 50 <= tir <= 75

    def test_calculate_tir_empty(self):
        assert _calculate_tir([]) == 0.0

    def test_analyze_patterns_insufficient(self):
        result = _analyze_patterns([100], [datetime.now()])
        assert result["status"] == "insufficient_data"

    def test_analyze_patterns_sufficient(self):
        now = datetime.now()
        timestamps = [now - timedelta(hours=i) for i in range(100)]
        values = [100 + (i % 40) for i in range(100)]
        result = _analyze_patterns(values, timestamps)
        assert "morning_avg" in result
        assert "afternoon_avg" in result
        assert "trend" in result


class TestGlucoseAlertClassification:
    def test_classify_alert_critical_low(self):
        from app.models.glucose_observation import GlucoseObservation
        obs = GlucoseObservation(
            id="test", user_id="u1", value=50,
            effective_datetime=datetime.now(), unit="mg/dL"
        )
        assert obs.classify_alert() == "critical"

    def test_classify_alert_warning_low(self):
        from app.models.glucose_observation import GlucoseObservation
        obs = GlucoseObservation(
            id="test", user_id="u1", value=65,
            effective_datetime=datetime.now(), unit="mg/dL"
        )
        assert obs.classify_alert() == "warning"

    def test_classify_alert_normal(self):
        from app.models.glucose_observation import GlucoseObservation
        obs = GlucoseObservation(
            id="test", user_id="u1", value=120,
            effective_datetime=datetime.now(), unit="mg/dL"
        )
        assert obs.classify_alert() == "normal"

    def test_classify_alert_warning_high(self):
        from app.models.glucose_observation import GlucoseObservation
        obs = GlucoseObservation(
            id="test", user_id="u1", value=240,
            effective_datetime=datetime.now(), unit="mg/dL"
        )
        assert obs.classify_alert() == "warning"

    def test_classify_alert_critical_high(self):
        from app.models.glucose_observation import GlucoseObservation
        obs = GlucoseObservation(
            id="test", user_id="u1", value=300,
            effective_datetime=datetime.now(), unit="mg/dL"
        )
        assert obs.classify_alert() == "critical"