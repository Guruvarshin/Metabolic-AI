from inspect import isawaitable
from typing import Any

from bson import ObjectId
from pymongo import ASCENDING, DESCENDING, AsyncMongoClient

from app.core.config import Settings


class Mongo:
    def __init__(self) -> None:
        self.client: AsyncMongoClient | None = None
        self.db: Any | None = None

    async def connect(self, settings: Settings) -> None:
        self.client = AsyncMongoClient(settings.mongodb_uri, uuidRepresentation="standard")
        self.db = self.client[settings.mongodb_db_name]
        await self.db.command("ping")
        await self.create_indexes()

    async def close(self) -> None:
        if self.client:
            result = self.client.close()
            if isawaitable(result):
                await result

    async def create_indexes(self) -> None:
        await self.db.users.create_index("firebase_uid", unique=True)
        await self.db.users.create_index([("updated_at", DESCENDING)])
        await self.db.food_entries.create_index([("user_id", ASCENDING), ("date", DESCENDING)])
        await self.db.exercise_entries.create_index([("user_id", ASCENDING), ("date", DESCENDING)])
        await self.db.weight_logs.create_index([("user_id", ASCENDING), ("date", DESCENDING)])
        await self.db.daily_summaries.create_index([("user_id", ASCENDING), ("date", DESCENDING)], unique=True)
        await self.db.rewards.create_index([("user_id", ASCENDING), ("reward_key", ASCENDING)], unique=True)
        await self.db.ai_runs.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
        await self.db.nutrition_cache.create_index("cache_key", unique=True)


mongo = Mongo()


def object_id(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise ValueError("Invalid ObjectId")
    return ObjectId(value)


def serialize_doc(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if not doc:
        return None
    serialized = dict(doc)
    if "_id" in serialized:
        serialized["id"] = str(serialized.pop("_id"))
    return serialized


def serialize_docs(docs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [serialize_doc(doc) for doc in docs if doc]
