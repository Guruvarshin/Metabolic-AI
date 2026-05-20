import hashlib
from datetime import datetime
from typing import Any

from app.services.huggingface import HuggingFaceService


class NutritionEstimator:
    def __init__(self, hf: HuggingFaceService, db: Any) -> None:
        self.hf = hf
        self.db = db

    async def estimate(
        self,
        food_name: str,
        quantity: float,
        unit: str,
        context: dict[str, Any] | None = None,
        retrieved_aliases: list[dict[str, Any]] | None = None,
        force_refresh: bool = False,
    ) -> dict[str, Any]:
        cache_key = self._cache_key(food_name, quantity, unit, context)
        cached = None if force_refresh else await self.db.nutrition_cache.find_one({"cache_key": cache_key})
        if cached and cached.get("result"):
            result = cached["result"]
            if result.get("source") == "AI-calculated nutrition estimate":
                return result

        result = await self._estimate_with_llm(food_name, quantity, unit, context, retrieved_aliases or [])

        await self.db.nutrition_cache.update_one(
            {"cache_key": cache_key},
            {"$set": {"cache_key": cache_key, "result": result, "updated_at": datetime.utcnow()}},
            upsert=True,
        )
        return result

    async def _estimate_with_llm(
        self,
        food_name: str,
        quantity: float,
        unit: str,
        context: dict[str, Any] | None,
        retrieved_aliases: list[dict[str, Any]],
    ) -> dict[str, Any]:
        system = (
            "You are an AI nutrition calculator for Indian, Tamil, and global foods. "
            "Calculate calories and macros from your nutrition knowledge only; do not use external nutrition APIs. "
            "Use the consumed quantity and unit exactly. When a household unit or local dish is ambiguous, infer a realistic "
            "home-cooked serving size and explain that assumption. Prefer common Indian/Tamil recipe assumptions for dishes "
            "such as kambu koozh, ragi kali, dosa, idli, pongal, sambar rice, curd rice, and similar foods. "
            "Return only JSON with food_name, calories, protein_g, fat_g, carbs_g, fiber_g, confidence, unit_assumption, "
            "assumptions, and calculation_basis. calories and all macro fields must be numbers for the full consumed portion, "
            "not per 100g. confidence must be between 0 and 1. Do not output ranges."
        )
        payload = {
            "food_name": food_name,
            "quantity": quantity,
            "unit": unit,
            "context": context or {},
            "retrieved_aliases": [
                match.get("metadata", {}) for match in retrieved_aliases[:3]
            ],
        }
        try:
            estimated = await self.hf.generate_json(system, str(payload))
            nutrition = {
                "calories": round(float(estimated.get("calories", 0)), 2),
                "protein_g": round(float(estimated.get("protein_g", 0)), 2),
                "fat_g": round(float(estimated.get("fat_g", 0)), 2),
                "carbs_g": round(float(estimated.get("carbs_g", 0)), 2),
                "fiber_g": round(float(estimated.get("fiber_g", 0)), 2),
            }
            if nutrition["calories"] <= 0:
                raise ValueError("AI nutrition calculation returned zero calories")
            if any(value < 0 for value in nutrition.values()):
                raise ValueError("AI nutrition calculation returned a negative nutrient value")

            confidence = self._confidence_float(estimated.get("confidence"), 0.62)
            return {
                "food_name": str(estimated.get("food_name") or food_name).title(),
                "query": food_name,
                "quantity": quantity,
                "unit": unit,
                "nutrition": nutrition,
                "source": "AI-calculated nutrition estimate",
                "model": estimated.get("_hf_model") or self.hf.llm_model,
                "confidence": confidence,
                "unit_assumption": self._to_text(estimated.get("unit_assumption")),
                "assumptions": self._to_text(
                    estimated.get("assumptions", "Estimated from common recipe and portion assumptions.")
                ),
                "calculation_basis": self._to_text(estimated.get("calculation_basis")),
            }
        except Exception as exc:
            raise RuntimeError(f"AI nutrition calculation failed: {exc}") from exc

    def _cache_key(self, food_name: str, quantity: float, unit: str, context: dict[str, Any] | None) -> str:
        raw = f"{food_name.strip().lower()}:{quantity}:{unit.strip().lower()}:{context or {}}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _to_text(self, value: Any) -> str | None:
        if value is None:
            return None
        if isinstance(value, str):
            return value
        return str(value)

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
