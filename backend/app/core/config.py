from functools import lru_cache
from typing import Any

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Metabolic AI"
    environment: str = "development"
    debug: bool = False
    port: int = 8000

    mongodb_uri: str = Field(..., alias="MONGODB_URI")
    mongodb_db_name: str = Field("calorie_tracker", alias="MONGODB_DB_NAME")

    firebase_project_id: str = Field(..., alias="FIREBASE_PROJECT_ID")
    firebase_client_email: str = Field(..., alias="FIREBASE_CLIENT_EMAIL")
    firebase_private_key: str = Field(..., alias="FIREBASE_PRIVATE_KEY")

    pinecone_api_key: str = Field(..., alias="PINECONE_API_KEY")
    pinecone_index_name: str = Field("nutrition-index", alias="PINECONE_INDEX_NAME")
    pinecone_index_dimension: int = Field(768, alias="PINECONE_INDEX_DIMENSION")

    huggingface_api_key: str = Field(..., alias="HUGGINGFACE_API_KEY")
    hf_llm_model: str = Field("Qwen/Qwen2.5-3B-Instruct", alias="HF_LLM_MODEL")
    hf_llm_fallback_models: str = Field(
        "Qwen/Qwen2.5-1.5B-Instruct,Qwen/Qwen2.5-7B-Instruct",
        alias="HF_LLM_FALLBACK_MODELS",
    )
    hf_embedding_model: str = Field("BAAI/bge-base-en-v1.5", alias="HF_EMBEDDING_MODEL")
    hf_provider: str = Field("auto", alias="HF_PROVIDER")
    hf_timeout_seconds: float = Field(25, alias="HF_TIMEOUT_SECONDS")

    cors_origins: str = Field("http://localhost:3000", alias="CORS_ORIGINS")

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug(cls, value: Any) -> bool:
        if isinstance(value, str) and value.lower() in {"release", "prod", "production"}:
            return False
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def hf_llm_fallback_model_list(self) -> list[str]:
        return [model.strip() for model in self.hf_llm_fallback_models.split(",") if model.strip()]

    @property
    def firebase_credentials(self) -> dict[str, str]:
        return {
            "type": "service_account",
            "project_id": self.firebase_project_id,
            "client_email": self.firebase_client_email,
            "private_key": self.firebase_private_key.replace("\\n", "\n"),
            "token_uri": "https://oauth2.googleapis.com/token",
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
