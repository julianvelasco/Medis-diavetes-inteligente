from datetime import datetime, timedelta
from typing import Annotated, Any
import numpy as np

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, get_current_active_user
from app.models.user import User
from app.repositories.glucose_repository import GlucoseRepository
from app.services.ai.glucose_predictor import GlucosePredictor


router = APIRouter()

_predictor_cache: dict[str, GlucosePredictor] = {}
_MODEL_PATH = "/tmp/glucose_model.joblib"


@router.get("/predict")
async def predict_glucose(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    horizon_hours: int = 1,
):
    if horizon_hours not in (1, 2, 3):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="horizon_hours must be 1, 2, or 3",
        )

    repo = GlucoseRepository(db)
    observations = await repo.get_by_user(current_user.id, limit=50)

    if len(observations) < 6:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Insufficient data for prediction (minimum 6 readings required)",
        )

    # Asegurar orden cronológico para el entrenamiento y predicción
    observations.reverse()

    values = [float(o.value) for o in observations]
    timestamps = [o.effective_datetime for o in observations]

    predictor = GlucosePredictor()
    predictor.load(_MODEL_PATH)

    if predictor.model is None:
        X, y = _create_training_data(values, timestamps)
        if len(X) > 10:
            predictor.train(X, y)
            predictor.save(_MODEL_PATH)

    result = predictor.predict(values, timestamps)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not generate prediction",
        )

    next_time = timestamps[-1] + timedelta(hours=horizon_hours)
    result["predicted_for"] = next_time.isoformat()
    result["horizon_hours"] = horizon_hours

    return result


@router.get("/trends")
async def get_glucose_trends(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = 7,
):
    if days < 1 or days > 30:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="days must be between 1 and 30",
        )

    repo = GlucoseRepository(db)
    observations = await repo.get_by_user(
        current_user.id,
        limit=500,
        before_datetime=datetime.now(),
    )

    if not observations:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No observations found",
        )

    values = [o.value for o in observations]
    timestamps = [o.effective_datetime for o in observations]

    daily_stats = _compute_daily_stats(values, timestamps)

    patterns = _analyze_patterns(values, timestamps)

    return {
        "period_days": days,
        "daily_statistics": daily_stats,
        "patterns": patterns,
        "estimated_hba1c": round((np.mean(values) + 109.3) / 30.6, 1),
        "time_in_range_70_180": _calculate_tir(values),
        "reading_count": len(values),
    }


def _create_training_data(values: list[float], timestamps: list[datetime]) -> tuple[np.ndarray, np.ndarray]:
    if len(values) < 7:
        return np.array([]), np.array([])

    X, y = [], []
    for i in range(6, len(values)):
        window = values[max(0, i-6):i+1]
        hours = [(timestamps[max(0, i-6):i+1][j].hour + timestamps[max(0, i-6):i+1][j].minute/60) for j in range(len(timestamps[max(0, i-6):i+1]))]

        features = [
            window[-2] if len(window) >= 2 else window[-1],
            window[-4] if len(window) >= 4 else window[-1],
            window[-7] if len(window) >= 7 else window[-1],
            np.mean(window[-4:]) if len(window) >= 4 else window[-1],
            np.std(window[-4:]) if len(window) >= 4 else 0,
            np.mean(window[-7:]) if len(window) >= 7 else window[-1],
            np.std(window[-7:]) if len(window) >= 7 else 0,
            hours[-1] if hours else 12,
            timestamps[i].weekday(),
            window[-1] - (window[-2] if len(window) >= 2 else 0),
            window[-1] - (window[-4] if len(window) >= 4 else 0),
        ]
        X.append(features)
        y.append(values[i])

    return np.array(X), np.array(y)


def _compute_daily_stats(values: list[float], timestamps: list[datetime]) -> list[dict[str, Any]]:
    daily: dict[str, list[float]] = {}
    for v, t in zip(values, timestamps):
        day = t.date().isoformat()
        daily.setdefault(day, []).append(v)

    stats = []
    for day in sorted(daily.keys()):
        vals = daily[day]
        stats.append({
            "date": day,
            "mean": round(np.mean(vals), 1),
            "min": min(vals),
            "max": max(vals),
            "std": round(np.std(vals), 1),
            "readings": len(vals),
            "tir": _calculate_tir(vals),
        })
    return stats[-14:]


def _analyze_patterns(values: list[float], timestamps: list[datetime]) -> dict[str, Any]:
    if len(values) < 3:
        return {"status": "insufficient_data"}

    morning = [v for t, v in zip(timestamps, values) if 5 <= t.hour < 11]
    afternoon = [v for t, v in zip(timestamps, values) if 11 <= t.hour < 17]
    evening = [v for t, v in zip(timestamps, values) if 17 <= t.hour < 23]
    night = [v for t, v in zip(timestamps, values) if 23 <= t.hour or t.hour < 5]

    return {
        "morning_avg": round(np.mean(morning), 1) if morning else None,
        "afternoon_avg": round(np.mean(afternoon), 1) if afternoon else None,
        "evening_avg": round(np.mean(evening), 1) if evening else None,
        "night_avg": round(np.mean(night), 1) if night else None,
        "trend": "stable" if np.std(values) < 30 else "variable",
    }


def _calculate_tir(values: list[float]) -> float:
    if not values:
        return 0.0
    in_range = sum(70 <= v <= 180 for v in values)
    return round(in_range / len(values) * 100, 1)