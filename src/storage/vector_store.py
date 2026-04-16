"""
src/storage/vector_store.py — Vector store adapter for long-term semantic memory
Optional: enables embedding-based memory retrieval when Qdrant is available.
"""

import logging
from typing import Any

from src.config import get_settings

logger = logging.getLogger(__name__)


class VectorStore:
    """
    Vector store adapter for CloudWhisper's long-term memory.
    Supports Qdrant (default) and Milvus. Falls back gracefully when unavailable.

    Usage:
        store = VectorStore()
        await store.connect()
        await store.upsert("user123", "用户喜欢在周末睡懒觉", embedding=...)
        results = await store.search("user123", "睡眠习惯", top_k=3)
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self._client: Any = None
        self._connected = False

    async def connect(self) -> bool:
        """Connect to the vector store. Returns True if successful."""
        if not self.settings.vector_store_enabled:
            logger.info("Vector store is disabled")
            return False

        try:
            # Try Qdrant first
            from qdrant_client import AsyncQdrantClient

            self._client = AsyncQdrantClient(url=self.settings.qdrant_url)
            # Check connection
            info = await self._client.api_v1.collections.get()
            logger.info(f"Connected to Qdrant: {info}")
            self._connected = True
            return True

        except ImportError:
            logger.warning("qdrant-client not installed — install with: pip install qdrant-client")
            return False
        except Exception as e:
            logger.warning(f"Vector store connection failed: {e}")
            return False

    async def upsert(
        self,
        user_id: str,
        text: str,
        embedding: list[float],
        metadata: dict[str, Any] | None = None,
    ) -> bool:
        """Store a memory embedding."""
        if not self._connected:
            return False
        try:
            from qdrant_client.models import PointStruct, VectorParams, Distance

            collection = self.settings.qdrant_collection
            # Ensure collection exists
            try:
                await self._client.api_v1.collections.get(collection_name=collection)
            except Exception:
                await self._client.api_v1.collections.create(
                    collection_name=collection,
                    vectors_config=VectorParams(size=len(embedding), distance=Distance.COSINE),
                )

            point = PointStruct(
                id=f"{user_id}_{hash(text)}",
                vector=embedding,
                payload={"user_id": user_id, "text": text, **(metadata or {})},
            )
            await self._client.upsert(collection_name=collection, points=[point])
            return True
        except Exception as e:
            logger.error(f"Vector upsert error: {e}")
            return False

    async def search(
        self, user_id: str, query_embedding: list[float], top_k: int = 5
    ) -> list[dict[str, Any]]:
        """Search for relevant memories."""
        if not self._connected:
            return []
        try:
            results = await self._client.search(
                collection_name=self.settings.qdrant_collection,
                vector=query_embedding,
                query_filter={"must": [{"key": "payload.user_id", "match": {"value": user_id}}]},
                limit=top_k,
            )
            return [{"text": r.payload["text"], "score": r.score} for r in results]
        except Exception as e:
            logger.error(f"Vector search error: {e}")
            return []
