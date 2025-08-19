"""BDD Vector Search - Core package."""

__version__ = "1.0.0"
__author__ = "Sankhadeep Das"
__description__ = "Semantic search for BDD test scenarios using vector database"

from .config import settings, get_qdrant_config, get_embedding_config

__all__ = ["settings", "get_qdrant_config", "get_embedding_config"]