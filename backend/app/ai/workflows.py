from datetime import datetime
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.services.calculations import (
    calculate_plan,
    estimate_steps_duration_minutes,
)
from app.services.huggingface import (
    HuggingFaceService,
    heuristic_exercise_parse,
    heuristic_food_parse,
    normalize_food_extraction,
)
from app.services.pinecone_service import PineconeService
from app.services.nutrition_estimator import NutritionEstimator
from app.services.exercise_estimator import ExerciseEstimator


class GraphState(TypedDict, total=False):
    user_id: str
    input_text: str
    user_weight_kg: float
    profile: dict[str, Any]
    extracted: dict[str, Any]
    retrieved: list[dict[str, Any]]
    result: dict[str, Any]
    plan: dict[str, Any]
    error: str | None


class WorkflowRunner:
    def __init__(
        self,
        hf: HuggingFaceService,
        pinecone: PineconeService,
        nutrition: NutritionEstimator,
        exercise_estimator: ExerciseEstimator,
        db: Any,
    ) -> None:
        self.hf = hf
        self.pinecone = pinecone
        self.nutrition = nutrition
        self.exercise_estimator = exercise_estimator
        self.db = db
        self.food_graph = self._build_food_graph()
        self.exercise_graph = self._build_exercise_graph()
        self.onboarding_graph = self._build_onboarding_graph()

    async def parse_food(self, user_id: str, input_text: str) -> dict[str, Any]:
        state = await self.food_graph.ainvoke({"user_id": user_id, "input_text": input_text})
        return state["result"]

    async def parse_exercise(self, user_id: str, input_text: str, user_weight_kg: float) -> dict[str, Any]:
        state = await self.exercise_graph.ainvoke(
            {"user_id": user_id, "input_text": input_text, "user_weight_kg": user_weight_kg}
        )
        return state["result"]

    async def build_plan(self, user_id: str, profile: dict[str, Any]) -> dict[str, Any]:
        state = await self.onboarding_graph.ainvoke({"user_id": user_id, "profile": profile})
        return state["result"]

    def _build_food_graph(self):
        graph = StateGraph(GraphState)
        graph.add_node("extract", self._extract_food)
        graph.add_node("retrieve", self._retrieve_food_aliases)
        graph.add_node("estimate", self._estimate_food_nutrition)
        graph.add_node("persist", self._persist_food_trace)
        graph.set_entry_point("extract")
        graph.add_edge("extract", "retrieve")
        graph.add_edge("retrieve", "estimate")
        graph.add_edge("estimate", "persist")
        graph.add_edge("persist", END)
        return graph.compile()

    def _build_exercise_graph(self):
        graph = StateGraph(GraphState)
        graph.add_node("extract", self._extract_exercise)
        graph.add_node("retrieve", self._retrieve_exercise_aliases)
        graph.add_node("calculate", self._calculate_exercise)
        graph.add_node("persist", self._persist_exercise_trace)
        graph.set_entry_point("extract")
        graph.add_edge("extract", "retrieve")
        graph.add_edge("retrieve", "calculate")
        graph.add_edge("calculate", "persist")
        graph.add_edge("persist", END)
        return graph.compile()

    def _build_onboarding_graph(self):
        graph = StateGraph(GraphState)
        graph.add_node("calculate", self._calculate_onboarding_plan)
        graph.add_node("explain", self._explain_onboarding_plan)
        graph.add_node("persist", self._persist_onboarding_trace)
        graph.set_entry_point("calculate")
        graph.add_edge("calculate", "explain")
        graph.add_edge("explain", "persist")
        graph.add_edge("persist", END)
        return graph.compile()

    async def _extract_food(self, state: GraphState) -> GraphState:
        system = (
            "Extract food logging details from natural language. Do not estimate calories in this step. "
            "Preserve local/Indian/Tamil dish names exactly when possible. "
            "Return JSON with food_name, quantity, unit, meal_type, time_eaten, notes, confidence. "
            "meal_type must be one of breakfast, lunch, snacks, dinner, or null. "
            "time_eaten must be HH:MM 24-hour format or null."
        )
        try:
            extracted = await self.hf.generate_json(system, state["input_text"])
            extracted.setdefault("confidence", 0.75)
        except Exception as exc:
            extracted = heuristic_food_parse(state["input_text"])
            extracted["llm_error"] = str(exc)
        extracted = normalize_food_extraction(state["input_text"], extracted)
        return {"extracted": extracted}

    async def _retrieve_food_aliases(self, state: GraphState) -> GraphState:
        extracted = state.get("extracted", {})
        try:
            vector = await self.hf.embed(extracted.get("food_name", state["input_text"]))
            retrieved = await self.pinecone.query("food_aliases", vector)
        except Exception as exc:
            retrieved = []
            extracted["retrieval_error"] = str(exc)
        return {"retrieved": retrieved, "extracted": extracted}

    async def _estimate_food_nutrition(self, state: GraphState) -> GraphState:
        extracted = state["extracted"]
        retrieved = state.get("retrieved", [])
        top = retrieved[0] if retrieved else None
        query = extracted.get("food_name", state["input_text"])
        if top and top.get("score", 0) >= 0.72:
            query = top.get("metadata", {}).get("name") or query
        try:
            estimate = await self.nutrition.estimate(
                query,
                float(extracted.get("quantity") or 1),
                extracted.get("unit") or "serving",
                context={
                    "meal_type": extracted.get("meal_type"),
                    "time_eaten": extracted.get("time_eaten"),
                    "notes": extracted.get("notes"),
                    "raw_input": state["input_text"],
                },
                retrieved_aliases=retrieved,
            )
            result = {
                "recognized": True,
                "needs_clarification": float(extracted.get("confidence", 0.0)) < 0.5
                or float(estimate.get("confidence", 0.0)) < 0.45,
                "confidence": min(float(extracted.get("confidence", 0.0)), float(estimate.get("confidence", 0.0))),
                "extracted": extracted,
                "retrieved_aliases": retrieved,
                "meal_type": extracted.get("meal_type"),
                "time_eaten": extracted.get("time_eaten"),
                **estimate,
            }
        except Exception as exc:
            result = {
                "recognized": False,
                "needs_clarification": True,
                "confidence": float(extracted.get("confidence", 0.0)),
                "extracted": extracted,
                "retrieved_aliases": retrieved,
                "error": str(exc),
            }
        return {"result": result}

    async def _persist_food_trace(self, state: GraphState) -> GraphState:
        await self._persist_trace(state, "food_parse")
        return state

    async def _extract_exercise(self, state: GraphState) -> GraphState:
        system = (
            "Extract exercise logging details from natural language. Do not calculate calories. "
            "Return JSON with exercise_name, sets, reps, duration_minutes, steps, intensity, notes, confidence. "
            "duration_minutes must be a number or null. steps must be a number or null. "
            "intensity must be light, moderate, intense, or null."
        )
        try:
            extracted = await self.hf.generate_json(system, state["input_text"])
            extracted.setdefault("confidence", 0.75)
        except Exception as exc:
            extracted = heuristic_exercise_parse(state["input_text"])
            extracted["llm_error"] = str(exc)
        return {"extracted": extracted}

    async def _retrieve_exercise_aliases(self, state: GraphState) -> GraphState:
        extracted = state.get("extracted", {})
        try:
            vector = await self.hf.embed(extracted.get("exercise_name", state["input_text"]))
            retrieved = await self.pinecone.query("exercise_aliases", vector)
        except Exception as exc:
            retrieved = []
            extracted["retrieval_error"] = str(exc)
        return {"retrieved": retrieved, "extracted": extracted}

    async def _calculate_exercise(self, state: GraphState) -> GraphState:
        extracted = state["extracted"]
        retrieved = state.get("retrieved", [])
        top_metadata = retrieved[0].get("metadata", {}) if retrieved else {}
        exercise_name = top_metadata.get("name") or extracted.get("exercise_name") or state["input_text"]
        intensity = extracted.get("intensity") or "moderate"
        duration = extracted.get("duration_minutes")
        if not duration and extracted.get("steps"):
            duration = estimate_steps_duration_minutes(int(extracted["steps"]))
        if not duration:
            duration = 30
            extracted["duration_assumption"] = "No duration was provided, so 30 minutes was used."
        estimate = await self.exercise_estimator.estimate(
            exercise_name,
            state["user_weight_kg"],
            duration_minutes=float(duration),
            steps=extracted.get("steps"),
            intensity=intensity,
            sets=extracted.get("sets"),
            reps=extracted.get("reps"),
            retrieved_met=top_metadata.get("met_value"),
            notes=extracted.get("notes"),
        )
        return {
            "result": {
                "recognized": True,
                "needs_clarification": float(extracted.get("confidence", 0.0)) < 0.5,
                "confidence": min(float(extracted.get("confidence", 0.0)), float(estimate.get("confidence", 0.0))),
                "retrieved_aliases": retrieved,
                "extracted": extracted,
                **estimate,
            }
        }

    async def _persist_exercise_trace(self, state: GraphState) -> GraphState:
        await self._persist_trace(state, "exercise_parse")
        return state

    async def _calculate_onboarding_plan(self, state: GraphState) -> GraphState:
        plan = calculate_plan(state["profile"])
        return {"plan": plan}

    async def _explain_onboarding_plan(self, state: GraphState) -> GraphState:
        plan = state["plan"]
        profile = state["profile"]
        system = (
            "Explain a deterministic calorie plan in concise, supportive language. "
            "Do not change or invent numeric targets. Use only the supplied JSON."
        )
        try:
            explanation = await self.hf.generate_json(
                system,
                f"Profile: {profile}\nPlan: {plan}\nReturn JSON with summary and cautions.",
            )
        except Exception:
            explanation = {
                "summary": "Your calorie target, macro targets, meal timing, and burn goal were calculated from your profile.",
                "cautions": "Express deficit modes can be aggressive; adjust with a qualified professional if you feel unwell.",
            }
        return {"result": {"plan": plan, "explanation": explanation}}

    async def _persist_onboarding_trace(self, state: GraphState) -> GraphState:
        await self._persist_trace(state, "onboarding_plan")
        return state

    async def _persist_trace(self, state: GraphState, run_type: str) -> None:
        await self.db.ai_runs.insert_one(
            {
                "user_id": state.get("user_id"),
                "run_type": run_type,
                "input_text": state.get("input_text"),
                "extracted": state.get("extracted"),
                "retrieved": state.get("retrieved"),
                "result": state.get("result"),
                "error": state.get("error"),
                "created_at": datetime.utcnow(),
            }
        )
