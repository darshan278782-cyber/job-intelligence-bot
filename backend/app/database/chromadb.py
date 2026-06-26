"""
ChromaDB vector database connection and collection management.

Provides:
- HTTP client connection to ChromaDB server
- Collection creation and management
- Health check
"""

from __future__ import annotations

import logging
from typing import Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config.settings import settings

logger = logging.getLogger(__name__)

# ─── ChromaDB Client ─────────────────────────────────
_chroma_client: Optional[chromadb.HttpClient] = None


def get_chroma_client() -> chromadb.HttpClient:
    """
    Get or create ChromaDB HTTP client.

    Returns a persistent HTTP client connected to the ChromaDB server.
    """
    global _chroma_client
    if _chroma_client is None:
        logger.info("Initializing ChromaDB connection...")
        try:
            _chroma_client = chromadb.HttpClient(
                host=settings.chromadb_host,
                port=settings.chromadb_port,
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                ),
            )
            # Verify connection
            _chroma_client.heartbeat()
            logger.info(
                "ChromaDB connection established",
                extra={
                    "host": settings.chromadb_host,
                    "port": settings.chromadb_port,
                },
            )
        except Exception as e:
            logger.error(f"Failed to connect to ChromaDB: {e}")
            raise
    return _chroma_client


def get_or_create_collection(
    name: str,
    metadata: Optional[dict] = None,
    embedding_function=None,
) -> chromadb.Collection:
    """
    Get or create a ChromaDB collection.

    Args:
        name: Collection name (will be prefixed with config prefix)
        metadata: Optional collection metadata
        embedding_function: Optional custom embedding function

    Returns:
        ChromaDB Collection instance
    """
    client = get_chroma_client()
    full_name = f"{settings.chromadb_collection_prefix}_{name}"

    kwargs = {"name": full_name}
    if metadata:
        kwargs["metadata"] = metadata
    if embedding_function:
        kwargs["embedding_function"] = embedding_function

    collection = client.get_or_create_collection(**kwargs)
    logger.debug(f"Collection '{full_name}' ready (count: {collection.count()})")
    return collection


def delete_collection(name: str) -> None:
    """Delete a ChromaDB collection."""
    client = get_chroma_client()
    full_name = f"{settings.chromadb_collection_prefix}_{name}"
    try:
        client.delete_collection(full_name)
        logger.info(f"Collection '{full_name}' deleted.")
    except Exception as e:
        logger.warning(f"Failed to delete collection '{full_name}': {e}")


def list_collections() -> list[str]:
    """List all collections in ChromaDB."""
    client = get_chroma_client()
    collections = client.list_collections()
    return [c.name for c in collections]


def check_chromadb_health() -> dict:
    """Check ChromaDB health and return status."""
    try:
        client = get_chroma_client()
        heartbeat = client.heartbeat()
        collections = client.list_collections()
        return {
            "status": "healthy",
            "chromadb": "connected",
            "heartbeat": heartbeat,
            "collections_count": len(collections),
        }
    except Exception as e:
        logger.error(f"ChromaDB health check failed: {e}")
        return {"status": "unhealthy", "chromadb": str(e)}


def reset_chroma_client() -> None:
    """Reset the ChromaDB client (useful for testing)."""
    global _chroma_client
    _chroma_client = None
    logger.info("ChromaDB client reset.")
