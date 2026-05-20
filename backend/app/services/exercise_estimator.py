from typing import Any

from app.services.calculations import calories_burned_met, estimate_steps_duration_minutes, resolve_met
from app.services.huggingface import HuggingFaceService


class ExerciseEstimator:
    def __init__(self, hf: HuggingFaceService) -> None:
        self.hf = hf

    async def estimate(
        self,
        exercise_name: str,
        weight_kg: float,
        duration_minutes: float | None = None,
        steps: int | None = None,
        intensity: str | None = "moderate",
        sets: int | None = None,
        reps: int | None = None,
        retrieved_met: float | None = None,
        notes: str | None = None,
    ) -> dict[str, Any]:
        duration = duration_minutes or (estimate_steps_duration_minutes(steps) if steps else None) or 30
        fallback_met = resolve_met(exercise_name, intensity, retrieved_met)
        fallback_calories = calories_burned_met(fallback_met, weight_kg, duration)
        payload = {
            "exercise_name": exercise_name,
            "weight_kg": weight_kg,
            "duration_minutes": duration,
            "steps": steps,
            "sets": sets,
            "reps": reps,
            "intensity": intensity,
            "retrieved_met": retrieved_met,
            "notes": notes,
            "fallback_met_formula": "calories = MET * weight_kg * duration_hours",
        }
        system = (
            "You are an AI exercise calorie burn calculator. Estimate a realistic MET value and calories burned "
            "for the activity using exercise science assumptions. Use the user's weight and duration. If steps are "
            "provided without duration, use the supplied duration estimate. Return only JSON with exercise_name, "
            "duration_minutes, intensity, met_value, calories_burned, confidence, assumptions, and calculation_basis. "
            "calories_burned must be for the full activity, not per hour."
        )
        try:
            estimated = await self.hf.generate_json(system, str(payload))
            met = self._positive_float(estimated.get("met_value"), fallback_met)
            duration = self._positive_float(estimated.get("duration_minutes"), duration)
            calories = self._positive_float(
                estimated.get("calories_burned"),
                calories_burned_met(met, weight_kg, duration),
            )
            confidence = self._confidence_float(estimated.get("confidence"), 0.65)
            return {
                "exercise_name": str(estimated.get("exercise_name") or exercise_name).title(),
                "duration_minutes": duration,
                "steps": steps,
                "sets": sets,
                "reps": reps,
                "intensity": str(estimated.get("intensity") or intensity or "moderate").lower(),
                "met_value": round(met, 2),
                "calories_burned": round(calories, 1),
                "source": "AI exercise burn estimate",
                "model": estimated.get("_hf_model"),
                "confidence": confidence,
                "assumptions": self._to_text(estimated.get("assumptions")),
                "calculation_basis": self._to_text(estimated.get("calculation_basis")),
            }
        except Exception as exc:
            return {
                "exercise_name": exercise_name.title(),
                "duration_minutes": duration,
                "steps": steps,
                "sets": sets,
                "reps": reps,
                "intensity": intensity or "moderate",
                "met_value": round(fallback_met, 2),
                "calories_burned": fallback_calories,
                "source": "MET formula fallback",
                "model": None,
                "confidence": 0.45,
                "assumptions": f"AI exercise estimate failed, so MET formula fallback was used: {exc}",
                "calculation_basis": "calories = MET * weight_kg * duration_hours",
            }

    def _positive_float(self, value: Any, default: float) -> float:
        try:
            parsed = float(value)
            return parsed if parsed > 0 else float(default)
        except (TypeError, ValueError):
            return float(default)

    def _confidence_float(self, value: Any, default: float) -> float:
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"high", "strong"}:
                return 0.85
            if normalized in {"medium", "moderate"}:
                return 0.65
            if normalized in {"low", "weak"}:
                return 0.35
        try:
            return max(0.0, min(1.0, float(value)))
        except (TypeError, ValueError):
            return default

    def _to_text(self, value: Any) -> str | None:
        if value is None:
            return None
        if isinstance(value, str):
            return value
        return str(value)
