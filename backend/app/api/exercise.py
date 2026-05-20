from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.firebase import AuthUser, get_current_user
from app.db.mongo import object_id, serialize_doc, serialize_docs
from app.schemas.api import ExerciseEntryCreate, ExerciseEntryUpdate, ExerciseRecalculateRequest, ParseRequest
from app.services.calculations import estimate_steps_duration_minutes
from app.services.summaries import recompute_daily_summary

router = APIRouter(prefix="/exercise", tags=["exercise"])


async def _current_weight(db, uid: str) -> float:
    user = await db.users.find_one({"firebase_uid": uid})
    if not user or not user.get("profile"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile required")
    return float(user["profile"]["weight_kg"])


@router.post("/parse")
async def parse_exercise(payload: ParseRequest, request: Request, user: AuthUser = Depends(get_current_user)):
    weight = await _current_weight(request.app.state.db, user.uid)
    return await request.app.state.workflows.parse_exercise(user.uid, payload.input_text, weight)


@router.get("/entries")
async def list_exercise_entries(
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
    docs = await request.app.state.db.exercise_entries.find(query).sort("date", -1).to_list(length=1000)
    return serialize_docs(docs)


@router.post("/entries", status_code=status.HTTP_201_CREATED)
async def create_exercise_entry(
    payload: ExerciseEntryCreate,
    request: Request,
    user: AuthUser = Depends(get_current_user),
):
    db = request.app.state.db
    weight = await _current_weight(db, user.uid)
    duration = payload.duration_minutes
    if not duration and payload.steps:
        duration = estimate_steps_duration_minutes(payload.steps)
    if not duration:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Duration or steps required")
    estimate = await request.app.state.exercise_estimator.estimate(
        payload.exercise_name,
        weight,
        duration_minutes=duration,
        steps=payload.steps,
        intensity=payload.intensity,
        sets=payload.sets,
        reps=payload.reps,
        retrieved_met=payload.met_value,
        notes=payload.notes,
    )
    doc = {
        "user_id": user.uid,
        "date": payload.date,
        "exercise_name": estimate["exercise_name"],
        "sets": payload.sets,
        "reps": payload.reps,
        "duration_minutes": estimate["duration_minutes"],
        "steps": payload.steps,
        "intensity": estimate["intensity"],
        "time_logged": payload.time_logged,
        "met_value": estimate["met_value"],
        "calories_burned": estimate["calories_burned"],
        "source": estimate.get("source"),
        "burn_model": estimate.get("model"),
        "burn_assumptions": estimate.get("assumptions"),
        "calculation_basis": estimate.get("calculation_basis"),
        "notes": payload.notes,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }
    result = await db.exercise_entries.insert_one(doc)
    await recompute_daily_summary(db, user.uid, payload.date)
    return serialize_doc(await db.exercise_entries.find_one({"_id": result.inserted_id}))


@router.put("/entries/{entry_id}")
async def update_exercise_entry(
    entry_id: str,
    payload: ExerciseEntryUpdate,
    request: Request,
    user: AuthUser = Depends(get_current_user),
):
    db = request.app.state.db
    existing = await db.exercise_entries.find_one({"_id": object_id(entry_id), "user_id": user.uid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exercise entry not found")
    updates = payload.model_dump(exclude_unset=True)
    merged = {**existing, **updates}
    weight = await _current_weight(db, user.uid)
    duration = merged.get("duration_minutes") or estimate_steps_duration_minutes(merged.get("steps", 0))
    estimate = await request.app.state.exercise_estimator.estimate(
        merged["exercise_name"],
        weight,
        duration_minutes=duration,
        steps=merged.get("steps"),
        intensity=merged.get("intensity"),
        sets=merged.get("sets"),
        reps=merged.get("reps"),
        retrieved_met=merged.get("met_value"),
        notes=merged.get("notes"),
    )
    updates.update(
        {
            "exercise_name": estimate["exercise_name"],
            "duration_minutes": estimate["duration_minutes"],
            "intensity": estimate["intensity"],
            "met_value": estimate["met_value"],
            "calories_burned": estimate["calories_burned"],
            "source": estimate.get("source"),
            "burn_model": estimate.get("model"),
            "burn_assumptions": estimate.get("assumptions"),
            "calculation_basis": estimate.get("calculation_basis"),
            "updated_at": datetime.utcnow(),
        }
    )
    await db.exercise_entries.update_one({"_id": existing["_id"]}, {"$set": updates})
    updated = await db.exercise_entries.find_one({"_id": existing["_id"]})
    await recompute_daily_summary(db, user.uid, updated["date"])
    if updated["date"] != existing["date"]:
        await recompute_daily_summary(db, user.uid, existing["date"])
    return serialize_doc(updated)


@router.delete("/entries/{entry_id}")
async def delete_exercise_entry(entry_id: str, request: Request, user: AuthUser = Depends(get_current_user)):
    db = request.app.state.db
    existing = await db.exercise_entries.find_one({"_id": object_id(entry_id), "user_id": user.uid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exercise entry not found")
    await db.exercise_entries.delete_one({"_id": existing["_id"]})
    await recompute_daily_summary(db, user.uid, existing["date"])
    return {"message": "Exercise entry deleted"}


@router.post("/recalculate")
async def recalculate_exercise(
    payload: ExerciseRecalculateRequest,
    request: Request,
    user: AuthUser = Depends(get_current_user),
):
    db = request.app.state.db
    weight = await _current_weight(db, user.uid)
    if payload.entry_id:
        existing = await db.exercise_entries.find_one({"_id": object_id(payload.entry_id), "user_id": user.uid})
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exercise entry not found")
        exercise_name = existing["exercise_name"]
        duration = existing.get("duration_minutes")
        intensity = existing.get("intensity")
        steps = existing.get("steps")
        sets = existing.get("sets")
        reps = existing.get("reps")
        notes = existing.get("notes")
        retrieved_met = existing.get("met_value")
    else:
        if not payload.exercise_name:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Exercise name required")
        exercise_name = payload.exercise_name
        duration = payload.duration_minutes or estimate_steps_duration_minutes(payload.steps or 0)
        intensity = payload.intensity
        steps = payload.steps
        sets = None
        reps = None
        notes = None
        retrieved_met = None
    estimate = await request.app.state.exercise_estimator.estimate(
        exercise_name,
        weight,
        duration_minutes=duration,
        steps=steps,
        intensity=intensity,
        sets=sets,
        reps=reps,
        retrieved_met=retrieved_met,
        notes=notes,
    )
    if payload.entry_id:
        await db.exercise_entries.update_one(
            {"_id": existing["_id"]},
            {
                "$set": {
                    "exercise_name": estimate["exercise_name"],
                    "duration_minutes": estimate["duration_minutes"],
                    "intensity": estimate["intensity"],
                    "met_value": estimate["met_value"],
                    "calories_burned": estimate["calories_burned"],
                    "source": estimate.get("source"),
                    "burn_model": estimate.get("model"),
                    "burn_assumptions": estimate.get("assumptions"),
                    "calculation_basis": estimate.get("calculation_basis"),
                    "updated_at": datetime.utcnow(),
                }
            },
        )
        await recompute_daily_summary(db, user.uid, existing["date"])
        return serialize_doc(await db.exercise_entries.find_one({"_id": existing["_id"]}))
    return estimate
