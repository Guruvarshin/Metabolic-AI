from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.ai.workflows import WorkflowRunner
from app.api import account, auth, exercise, food, onboarding, profile, rewards, stats
from app.core.config import get_settings
from app.core.firebase import initialize_firebase
from app.db.mongo import mongo
from app.services.huggingface import HuggingFaceService
from app.services.exercise_estimator import ExerciseEstimator
from app.services.nutrition_estimator import NutritionEstimator
from app.services.pinecone_service import PineconeService


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    initialize_firebase(settings)
    await mongo.connect(settings)

    hf = HuggingFaceService(
        settings.huggingface_api_key,
        settings.hf_llm_model,
        settings.hf_embedding_model,
        settings.hf_llm_fallback_model_list,
        settings.hf_provider,
        settings.hf_timeout_seconds,
    )
    pinecone = PineconeService(
        settings.pinecone_api_key,
        settings.pinecone_index_name,
        settings.pinecone_index_dimension,
    )
    pinecone.validate_dimension()

    app.state.db = mongo.db
    app.state.hf = hf
    app.state.pinecone = pinecone
    app.state.nutrition = NutritionEstimator(hf, mongo.db)
    app.state.exercise_estimator = ExerciseEstimator(hf)
    app.state.workflows = WorkflowRunner(
        hf,
        pinecone,
        app.state.nutrition,
        app.state.exercise_estimator,
        mongo.db,
    )

    yield
    await mongo.close()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="AI-powered calorie tracking API with Firebase Auth, MongoDB, Pinecone, Hugging Face nutrition estimation and LangGraph.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router, prefix="/api")
    app.include_router(account.router, prefix="/api")
    app.include_router(profile.router, prefix="/api")
    app.include_router(onboarding.router, prefix="/api")
    app.include_router(food.router, prefix="/api")
    app.include_router(exercise.router, prefix="/api")
    app.include_router(stats.router, prefix="/api")
    app.include_router(rewards.router, prefix="/api")

    @app.get("/health")
    async def health():
        return {"status": "ok", "service": settings.app_name, "environment": settings.environment}

    @app.get("/")
    async def root():
        return {"message": "Metabolic AI API", "docs": "/docs", "health": "/health"}

    return app


app = create_app()
