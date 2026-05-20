from typing import Any

from pinecone import Pinecone


class PineconeService:
    def __init__(self, api_key: str, index_name: str, expected_dimension: int) -> None:
        self.client = Pinecone(api_key=api_key)
        self.index_name = index_name
        self.expected_dimension = expected_dimension
        self.index = self.client.Index(index_name)

    def validate_dimension(self) -> None:
        description = self.client.describe_index(self.index_name)
        actual = getattr(description, "dimension", None)
        if actual is None and isinstance(description, dict):
            actual = description.get("dimension")
        if int(actual) != self.expected_dimension:
            raise RuntimeError(
                f"Pinecone index '{self.index_name}' dimension is {actual}; expected {self.expected_dimension}."
            )

    async def query(self, namespace: str, vector: list[float], top_k: int = 5) -> list[dict[str, Any]]:
        result = self.index.query(
            vector=vector,
            top_k=top_k,
            namespace=namespace,
            include_metadata=True,
        )
        matches = getattr(result, "matches", None) or result.get("matches", [])
        return [
            {
                "id": match.get("id") if isinstance(match, dict) else match.id,
                "score": match.get("score") if isinstance(match, dict) else match.score,
                "metadata": match.get("metadata", {}) if isinstance(match, dict) else match.metadata,
            }
            for match in matches
        ]

    async def upsert_aliases(self, namespace: str, records: list[dict[str, Any]]) -> None:
        vectors = [
            {
                "id": record["id"],
                "values": record["values"],
                "metadata": record["metadata"],
            }
            for record in records
        ]
        if vectors:
            self.index.upsert(vectors=vectors, namespace=namespace)

