import os
from pathlib import Path
from typing import Optional, Dict, Any


class GenericSettings:
    """Generic application configuration settings - fully parameterized."""
    
    # Project paths - configurable via environment variables
    PROJECT_ROOT: Path = Path(__file__).parent.parent
    
    # Generic ingestion paths (configurable) - using relative path
    INGESTION_PATH: Path = Path(os.getenv("INGESTION_PATH", "./data"))
    
    # Database settings
    VECTOR_DB_HOST: str = os.getenv("VECTOR_DB_HOST", "localhost")
    VECTOR_DB_PORT: int = int(os.getenv("VECTOR_DB_PORT", "6333"))
    VECTOR_DB_API_KEY: Optional[str] = os.getenv("VECTOR_DB_API_KEY")
    VECTOR_DB_TIMEOUT: int = int(os.getenv("VECTOR_DB_TIMEOUT", "30"))
    
    # Collection names (configurable)
    DEFAULT_COLLECTION: str = os.getenv("DEFAULT_COLLECTION", "scenarios")
    
    # Embedding model settings (configurable)
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-mpnet-base-v2")
    EMBEDDING_DIMENSION: int = int(os.getenv("EMBEDDING_DIMENSION", "768"))
    MAX_SEQUENCE_LENGTH: int = int(os.getenv("MAX_SEQUENCE_LENGTH", "512"))
    
    # Search settings
    DEFAULT_SEARCH_LIMIT: int = int(os.getenv("DEFAULT_SEARCH_LIMIT", "10"))
    MIN_SEARCH_SCORE: float = float(os.getenv("MIN_SEARCH_SCORE", "0.1"))
    MAX_SEARCH_RESULTS: int = int(os.getenv("MAX_SEARCH_RESULTS", "100"))
    
    # Reranking settings
    ENABLE_RERANKING: bool = os.getenv("ENABLE_RERANKING", "True").lower() == "true"
    RERANK_TOP_K: int = int(os.getenv("RERANK_TOP_K", "50"))
    FINAL_RESULTS_LIMIT: int = int(os.getenv("FINAL_RESULTS_LIMIT", "10"))
    
    # Reranking weights (configurable via environment)
    SEMANTIC_SIMILARITY_WEIGHT: float = float(os.getenv("SEMANTIC_SIMILARITY_WEIGHT", "0.5"))
    TAG_MATCH_WEIGHT: float = float(os.getenv("TAG_MATCH_WEIGHT", "0.25"))
    PRIORITY_WEIGHT: float = float(os.getenv("PRIORITY_WEIGHT", "0.15"))
    COMPLEXITY_WEIGHT: float = float(os.getenv("COMPLEXITY_WEIGHT", "0.05"))
    FUNCTIONAL_AREA_WEIGHT: float = float(os.getenv("FUNCTIONAL_AREA_WEIGHT", "0.05"))
    
    # Advanced reranking features
    ENABLE_CROSS_ENCODER_RERANK: bool = os.getenv("ENABLE_CROSS_ENCODER_RERANK", "False").lower() == "true"
    CROSS_ENCODER_MODEL: str = os.getenv("CROSS_ENCODER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
    ENABLE_DIVERSITY_RERANK: bool = os.getenv("ENABLE_DIVERSITY_RERANK", "True").lower() == "true"
    DIVERSITY_LAMBDA: float = float(os.getenv("DIVERSITY_LAMBDA", "0.3"))
    
    # API settings
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    API_RELOAD: bool = os.getenv("API_RELOAD", "True").lower() == "true"
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = os.getenv("LOG_FORMAT", "%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    
    # Performance settings
    BATCH_SIZE: int = int(os.getenv("BATCH_SIZE", "16"))
    MAX_WORKERS: int = int(os.getenv("MAX_WORKERS", "4"))
    ENABLE_GPU: bool = os.getenv("ENABLE_GPU", "False").lower() == "true"
    
    # Cache settings
    ENABLE_EMBEDDING_CACHE: bool = os.getenv("ENABLE_EMBEDDING_CACHE", "True").lower() == "true"
    CACHE_DIR: Path = Path(os.getenv("CACHE_DIR", "./cache"))
    
    # Application-specific settings (configurable for different domains)
    FEATURE_FILE_EXTENSION: str = os.getenv("FEATURE_FILE_EXTENSION", ".feature")  # Could be .story, .spec, etc.
    SCENARIO_KEYWORD: str = os.getenv("SCENARIO_KEYWORD", "Scenario")  # Could be "Test Case", "Use Case", etc.
    FEATURE_KEYWORD: str = os.getenv("FEATURE_KEYWORD", "Feature")  # Could be "Module", "Component", etc.
    
    def __init__(self):
        """Initialize settings."""
        pass


# Global settings instance
settings = GenericSettings()


def get_qdrant_config() -> Dict[str, Any]:
    """Get Qdrant-specific configuration."""
    return get_vector_db_config()  # Qdrant config is same as vector DB config


def get_vector_db_config() -> Dict[str, Any]:
    """Get vector database client configuration."""
    config = {
        "host": settings.VECTOR_DB_HOST,
        "port": settings.VECTOR_DB_PORT,
        "timeout": settings.VECTOR_DB_TIMEOUT,
    }
    
    if settings.VECTOR_DB_API_KEY:
        config["api_key"] = settings.VECTOR_DB_API_KEY
    
    return config


def get_embedding_config() -> Dict[str, Any]:
    """Get embedding model configuration."""
    return {
        "model_name": settings.EMBEDDING_MODEL,
        "dimension": settings.EMBEDDING_DIMENSION,
        "max_seq_length": settings.MAX_SEQUENCE_LENGTH,
        "device": "cuda" if settings.ENABLE_GPU else "cpu",
        "batch_size": settings.BATCH_SIZE,
    }


def get_collection_config(collection_name: Optional[str] = None) -> Dict[str, Any]:
    """Get collection configuration for vector storage."""
    return {
        "name": collection_name or settings.DEFAULT_COLLECTION,
        "vector_size": settings.EMBEDDING_DIMENSION,
        "distance": "Cosine",  # Cosine similarity for semantic search
    }


def validate_settings() -> Dict[str, str]:
    """Validate all settings and return any issues."""
    issues = {}
    
    # Check paths exist
    if not settings.INGESTION_PATH.exists():
        issues["INGESTION_PATH"] = f"Path does not exist: {settings.INGESTION_PATH}"
    
    # Check weight sum
    weight_sum = (
        settings.SEMANTIC_SIMILARITY_WEIGHT + 
        settings.TAG_MATCH_WEIGHT + 
        settings.PRIORITY_WEIGHT + 
        settings.COMPLEXITY_WEIGHT + 
        settings.FUNCTIONAL_AREA_WEIGHT
    )
    if abs(weight_sum - 1.0) > 0.01:
        issues["RERANKING_WEIGHTS"] = f"Weights sum to {weight_sum:.3f}, should be 1.0"
    
    # Check positive values
    if settings.EMBEDDING_DIMENSION <= 0:
        issues["EMBEDDING_DIMENSION"] = "Must be positive"
    
    if settings.VECTOR_DB_PORT <= 0 or settings.VECTOR_DB_PORT > 65535:
        issues["VECTOR_DB_PORT"] = "Must be valid port number (1-65535)"
    
    return issues


def get_application_info() -> Dict[str, Any]:
    """Get information about current application configuration."""
    return {
        "application_type": "Generic Scenario Vector Search",
        "ingestion_path": str(settings.INGESTION_PATH),
        "feature_extension": settings.FEATURE_FILE_EXTENSION,
        "scenario_keyword": settings.SCENARIO_KEYWORD,
        "feature_keyword": settings.FEATURE_KEYWORD,
        "embedding_model": settings.EMBEDDING_MODEL,
        "embedding_dimension": settings.EMBEDDING_DIMENSION,
        "default_collection": settings.DEFAULT_COLLECTION,
        "vector_db_host": settings.VECTOR_DB_HOST,
        "vector_db_port": settings.VECTOR_DB_PORT,
    }