import json
import re
from typing import Any

from huggingface_hub import AsyncInferenceClient


class HuggingFaceService:
    def __init__(
        self,
        api_key: str,
        llm_model: str,
        embedding_model: str,
        fallback_models: list[str] | None = None,
        provider: str | None = None,
        timeout_seconds: float = 25,
    ) -> None:
        self.api_key = api_key
        self.llm_model = llm_model
        self.embedding_model = embedding_model
        self.provider = provider if provider and provider != "auto" else None
        self.timeout_seconds = timeout_seconds
        self.models = self._dedupe_models([llm_model, *(fallback_models or [])])
        self.client = AsyncInferenceClient(token=api_key, provider=self.provider, timeout=timeout_seconds)

    async def generate_json(self, system: str, user: str) -> dict[str, Any]:
        messages = [
            {
                "role": "system",
                "content": f"{system}\nReturn only valid JSON. Do not wrap it in markdown.",
            },
            {"role": "user", "content": user},
        ]
        errors = []
        for model in self.models:
            try:
                response = await self.client.chat_completion(
                    messages=messages,
                    model=model,
                    max_tokens=420,
                    temperature=0.1,
                )
                parsed = self._parse_json(self._extract_chat_text(response))
                parsed["_hf_model"] = model
                return parsed
            except Exception as exc:
                errors.append(f"{model}: {exc}")
        raise RuntimeError("Hugging Face chat generation failed. " + " | ".join(errors))

    async def embed(self, text: str) -> list[float]:
        data = await self.client.feature_extraction(
            text,
            model=self.embedding_model,
            normalize=True,
            truncate=True,
        )
        return self._mean_pool(data)

    def _extract_text(self, data: Any) -> str:
        if isinstance(data, list) and data:
            item = data[0]
            if isinstance(item, dict):
                return str(item.get("generated_text") or item.get("text") or item)
            return str(item)
        if isinstance(data, dict):
            return str(data.get("generated_text") or data.get("text") or data)
        return str(data)

    def _extract_chat_text(self, data: Any) -> str:
        choices = self._get_value(data, "choices")
        if choices:
            choice = choices[0]
            message = self._get_value(choice, "message")
            content = self._get_value(message, "content") if message else self._get_value(choice, "text")
            return self._content_to_text(content)
        return self._extract_text(data)

    def _get_value(self, value: Any, key: str) -> Any:
        if isinstance(value, dict):
            return value.get(key)
        return getattr(value, key, None)

    def _content_to_text(self, content: Any) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts = []
            for item in content:
                if isinstance(item, dict):
                    parts.append(str(item.get("text") or item.get("content") or ""))
                else:
                    parts.append(str(getattr(item, "text", "") or getattr(item, "content", "") or item))
            return "".join(parts)
        return str(content)

    def _dedupe_models(self, models: list[str]) -> list[str]:
        seen = set()
        result = []
        for model in models:
            cleaned = str(model or "").strip()
            if cleaned and cleaned not in seen:
                result.append(cleaned)
                seen.add(cleaned)
        return result

    def _parse_json(self, text: str) -> dict[str, Any]:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            raise ValueError("Model did not return JSON")
        return json.loads(match.group(0))

    def _mean_pool(self, data: Any) -> list[float]:
        if hasattr(data, "tolist"):
            data = data.tolist()
        if not data:
            raise ValueError("Empty embedding response")
        if isinstance(data, list) and all(isinstance(x, (int, float)) for x in data):
            return [float(x) for x in data]
        if isinstance(data, list) and data and isinstance(data[0], list):
            vectors = data[0] if data and data and isinstance(data[0][0], list) else data
            length = len(vectors[0])
            pooled = [0.0] * length
            for vector in vectors:
                for idx, value in enumerate(vector):
                    pooled[idx] += float(value)
            return [value / len(vectors) for value in pooled]
        raise ValueError("Unsupported embedding response shape")


def heuristic_food_parse(text: str) -> dict[str, Any]:
    meal_type = infer_meal_type(text)
    time_eaten = infer_time_eaten(text)
    cleaned_text = clean_food_name(text)

    pattern = re.compile(
        r"(?P<qty>\d+(\.\d+)?)\s*(?P<unit>g|grams?|kg|ml|litres?|liters?|cups?|tbsp|tsp|spoons?|pieces?|servings?)?\s*(?P<food>.+)",
        flags=re.IGNORECASE,
    )
    match = pattern.search(cleaned_text)
    if not match:
        return {
            "food_name": cleaned_text,
            "quantity": 1,
            "unit": "serving",
            "meal_type": meal_type,
            "time_eaten": time_eaten,
            "confidence": 0.35,
        }
    food = clean_food_name(match.group("food").strip())
    return {
        "food_name": food,
        "quantity": float(match.group("qty")),
        "unit": match.group("unit") or "serving",
        "meal_type": meal_type,
        "time_eaten": time_eaten,
        "confidence": 0.55,
        "source": "heuristic_fallback",
    }


def normalize_food_extraction(raw_text: str, extracted: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(extracted or {})
    heuristic = heuristic_food_parse(raw_text)
    normalized["food_name"] = clean_food_name(str(normalized.get("food_name") or heuristic.get("food_name") or raw_text))
    normalized["quantity"] = _coerce_float(normalized.get("quantity"), heuristic.get("quantity", 1))
    normalized["unit"] = str(normalized.get("unit") or heuristic.get("unit") or "serving").lower()
    normalized["meal_type"] = _valid_meal(normalized.get("meal_type")) or heuristic.get("meal_type") or infer_meal_from_time(
        normalized.get("time_eaten") or heuristic.get("time_eaten")
    )
    normalized["time_eaten"] = normalize_time_value(normalized.get("time_eaten")) or heuristic.get("time_eaten")
    normalized["confidence"] = _coerce_float(normalized.get("confidence"), heuristic.get("confidence", 0.55))
    return normalized


def infer_meal_type(text: str) -> str | None:
    normalized = text.lower()
    if any(word in normalized for word in ["breakfast", "morning", "bf"]):
        return "breakfast"
    if any(word in normalized for word in ["lunch", "afternoon"]):
        return "lunch"
    if any(word in normalized for word in ["snack", "snacks", "evening", "tea time"]):
        return "snacks"
    if any(word in normalized for word in ["dinner", "night", "supper"]):
        return "dinner"
    return None


def infer_time_eaten(text: str) -> str | None:
    normalized = text.lower().replace(".", ":")
    time_match = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", normalized)
    if not time_match:
        time_match = re.search(r"\b(?:at|around|by)\s+(\d{1,2})(?::(\d{2}))?\b", normalized)
    if not time_match:
        return None
    hour = int(time_match.group(1))
    minute = int(time_match.group(2) or 0)
    meridiem = time_match.group(3) if len(time_match.groups()) >= 3 else None
    if meridiem == "pm" and hour < 12:
        hour += 12
    if meridiem == "am" and hour == 12:
        hour = 0
    if 0 <= hour <= 23 and 0 <= minute <= 59:
        return f"{hour:02d}:{minute:02d}"
    return None


def normalize_time_value(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip().lower().replace(".", ":")
    match = re.match(r"^(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$", text)
    if not match:
        return None
    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    meridiem = match.group(3)
    if meridiem == "pm" and hour < 12:
        hour += 12
    if meridiem == "am" and hour == 12:
        hour = 0
    if 0 <= hour <= 23 and 0 <= minute <= 59:
        return f"{hour:02d}:{minute:02d}"
    return None


def infer_meal_from_time(time_value: str | None) -> str | None:
    if not time_value:
        return None
    hour = int(time_value.split(":", 1)[0])
    if 4 <= hour <= 10:
        return "breakfast"
    if 11 <= hour <= 15:
        return "lunch"
    if 16 <= hour <= 18:
        return "snacks"
    if 19 <= hour <= 23:
        return "dinner"
    return None


def clean_food_name(food_name: str) -> str:
    cleaned = str(food_name).strip()
    cleaned = re.sub(r"\b(for|during)\s+(breakfast|lunch|snacks?|dinner)\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b(at|around|by)\s+\d{1,2}([:.]\d{2})?\s*(am|pm)?\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b(breakfast|lunch|snacks?|dinner|morning|evening|night)\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,.-")
    return cleaned or food_name


def _valid_meal(value: Any) -> str | None:
    if not value:
        return None
    normalized = str(value).lower().strip()
    if normalized == "snack":
        normalized = "snacks"
    return normalized if normalized in {"breakfast", "lunch", "snacks", "dinner"} else None


def _coerce_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def heuristic_exercise_parse(text: str) -> dict[str, Any]:
    normalized = text.lower()
    steps = re.search(r"(\d{3,6})\s*steps?", normalized)
    duration = re.search(r"(\d+(\.\d+)?)\s*(min|mins|minutes)", normalized)
    sets_reps = re.search(r"(\d+)\s*sets?.*?(\d+)\s*reps?", normalized)
    intensity = "intense" if any(word in normalized for word in ["hard", "intense", "vigorous"]) else "moderate"
    exercise = re.sub(r"\d+(\.\d+)?\s*(steps?|min|mins|minutes|sets?|reps?)", "", normalized).strip()
    return {
        "exercise_name": exercise or ("steps" if steps else text.strip()),
        "duration_minutes": float(duration.group(1)) if duration else None,
        "steps": int(steps.group(1)) if steps else None,
        "sets": int(sets_reps.group(1)) if sets_reps else None,
        "reps": int(sets_reps.group(2)) if sets_reps else None,
        "intensity": intensity,
        "confidence": 0.50,
        "source": "heuristic_fallback",
    }
