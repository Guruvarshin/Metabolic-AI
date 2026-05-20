from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.firebase import AuthUser, get_current_user
from app.db.mongo import object_id, serialize_doc, serialize_docs
from app.schemas.api import FoodEntryCreate, FoodEntryUpdate, FoodRecalculateRequest, ParseRequest
from app.services.summaries import recompute_daily_summary

router = APIRouter(prefix="/food", tags=["food"])


@router.post("/parse")
async def parse_food(payload: ParseRequest, request: Request, user: AuthUser = Depends(get_current_user)):
    return await request.app.state.workflows.parse_food(user.uid, payload.input_text)


@router.get("/entries")
async def list_food_entries(
    request: Request,
    date: str | None = None,
    days: int = 14,
    user: AuthUser = Depends(get_current_user),
):
    query = {"user_id": user.uid}
    if date:
        query["date"] = date
    else:
        start = (datetime.utcnow().date() - timedelta(days=max(min(days, 90), 1))).isoformat()
        query["date"] = {"$gte": start}
    docs = await request.app.state.db.food_entries.find(query).sort("date", -1).to_list(length=1000)
    return serialize_docs(docs)


@router.post("/entries", status_code=status.HTTP_201_CREATED)
async def create_food_entry(
    payload: FoodEntryCreate,
    request: Request,
    user: AuthUser = Depends(get_current_user),
):
    db = request.app.state.db
    nutrition_source = payload.nutrition if payload.nutrition and payload.nutrition.get("nutrition") else None
    if not nutrition_source:
        try:
            nutrition_source = await request.app.state.nutrition.estimate(
                payload.food_name,
                payload.quantity,
                payload.unit,
                context={"meal_type": payload.meal_type, "time_eaten": payload.time_eaten, "notes": payload.notes},
            )
        except RuntimeError as exc:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    nutrition = nutrition_source.get("nutrition", nutrition_source)
    doc = {
        "user_id": user.uid,
        "date": payload.date,
        "meal_type": payload.meal_type,
        "food_name": nutrition_source.get("food_name", payload.food_name),
        "quantity": payload.quantity,
        "unit": payload.unit,
        "time_eaten": payload.time_eaten,
        "calories": float(nutrition.get("calories", 0)),
        "protein_g": float(nutrition.get("protein_g", 0)),
        "fat_g": float(nutrition.get("fat_g", 0)),
        "carbs_g": float(nutrition.get("carbs_g", 0)),
        "fiber_g": float(nutrition.get("fiber_g", 0)),
        "source": nutrition_source.get("source", "AI-calculated nutrition estimate"),
        "nutrition_model": nutrition_source.get("model"),
        "unit_assumption": nutrition_source.get("unit_assumption"),
        "nutrition_assumptions": nutrition_source.get("assumptions"),
        "calculation_basis": nutrition_source.get("calculation_basis"),
        "notes": payload.notes,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }
    result = await db.food_entries.insert_one(doc)
    await recompute_daily_summary(db, user.uid, payload.date)
    return serialize_doc(await db.food_entries.find_one({"_id": result.inserted_id}))


@router.put("/entries/{entry_id}")
async def update_food_entry(
    entry_id: str,
    payload: FoodEntryUpdate,
    request: Request,
    user: AuthUser = Depends(get_current_user),
):
    db = request.app.state.db
    existing = await db.food_entries.find_one({"_id": object_id(entry_id), "user_id": user.uid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food entry not found")
    updates = payload.model_dump(exclude_unset=True)
    recalc_fields = {"food_name", "quantity", "unit"}
    should_recalculate = any(
        field in updates and str(updates[field]).strip().lower() != str(existing.get(field)).strip().lower()
        for field in recalc_fields
    )
    if should_recalculate:
        merged = {**existing, **updates}
        try:
            nutrition_source = await request.app.state.nutrition.estimate(
                merged["food_name"],
                merged["quantity"],
                merged["unit"],
                context={"meal_type": merged.get("meal_type"), "time_eaten": merged.get("time_eaten"), "notes": merged.get("notes")},
                force_refresh=True,
            )
        except RuntimeError as exc:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
        nutrition = nutrition_source["nutrition"]
        updates.update(
            {
                "food_name": nutrition_source["food_name"],
                "calories": float(nutrition.get("calories", 0)),
                "protein_g": float(nutrition.get("protein_g", 0)),
                "fat_g": float(nutrition.get("fat_g", 0)),
                "carbs_g": float(nutrition.get("carbs_g", 0)),
                "fiber_g": float(nutrition.get("fiber_g", 0)),
                "source": nutrition_source.get("source", "AI-calculated nutrition estimate"),
                "nutrition_model": nutrition_source.get("model"),
                "unit_assumption": nutrition_source.get("unit_assumption"),
                "nutrition_assumptions": nutrition_source.get("assumptions"),
                "calculation_basis": nutrition_source.get("calculation_basis"),
            }
        )
    updates["updated_at"] = datetime.utcnow()
    await db.food_entries.update_one({"_id": existing["_id"]}, {"$set": updates})
    updated = await db.food_entries.find_one({"_id": existing["_id"]})
    await recompute_daily_summary(db, user.uid, updated["date"])
    if updated["date"] != existing["date"]:
        await recompute_daily_summary(db, user.uid, existing["date"])
    return serialize_doc(updated)


@router.delete("/entries/{entry_id}")
async def delete_food_entry(entry_id: str, request: Request, user: AuthUser = Depends(get_current_user)):
    db = request.app.state.db
    existing = await db.food_entries.find_one({"_id": object_id(entry_id), "user_id": user.uid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food entry not found")
    await db.food_entries.delete_one({"_id": existing["_id"]})
    await recompute_daily_summary(db, user.uid, existing["date"])
    return {"message": "Food entry deleted"}


@router.post("/recalculate")
async def recalculate_food(
    payload: FoodRecalculateRequest,
    request: Request,
    user: AuthUser = Depends(get_current_user),
):
    db = request.app.state.db
    if payload.entry_id:
        existing = await db.food_entries.find_one({"_id": object_id(payload.entry_id), "user_id": user.uid})
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food entry not found")
        food_name = existing["food_name"]
        quantity = existing["quantity"]
        unit = existing["unit"]
        try:
            nutrition_source = await request.app.state.nutrition.estimate(
                food_name,
                quantity,
                unit,
                context={
                    "meal_type": existing.get("meal_type"),
                    "time_eaten": existing.get("time_eaten"),
                    "notes": existing.get("notes"),
                },
                force_refresh=True,
            )
        except RuntimeError as exc:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
        nutrition = nutrition_source["nutrition"]
        await db.food_entries.update_one(
            {"_id": existing["_id"]},
            {
                "$set": {
                    "food_name": nutrition_source.get("food_name", food_name),
                    "calories": float(nutrition.get("calories", 0)),
                    "protein_g": float(nutrition.get("protein_g", 0)),
                    "fat_g": float(nutrition.get("fat_g", 0)),
                    "carbs_g": float(nutrition.get("carbs_g", 0)),
                    "fiber_g": float(nutrition.get("fiber_g", 0)),
                    "source": nutrition_source.get("source", "AI-calculated nutrition estimate"),
                    "nutrition_model": nutrition_source.get("model"),
                    "unit_assumption": nutrition_source.get("unit_assumption"),
                    "nutrition_assumptions": nutrition_source.get("assumptions"),
                    "calculation_basis": nutrition_source.get("calculation_basis"),
                    "updated_at": datetime.utcnow(),
                }
            },
        )
        await recompute_daily_summary(db, user.uid, existing["date"])
        return serialize_doc(await db.food_entries.find_one({"_id": existing["_id"]}))
    else:
        if not payload.food_name or not payload.quantity or not payload.unit:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Food, quantity and unit required")
        food_name, quantity, unit = payload.food_name, payload.quantity, payload.unit
    try:
        return await request.app.state.nutrition.estimate(food_name, quantity, unit, force_refresh=True)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
