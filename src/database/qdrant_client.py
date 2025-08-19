import logging
from typing import List, Dict, Any, Optional, Tuple, Union
from dataclasses import asdict
import uuid
import asyncio
from contextlib import asynccontextmanager

try:
    from qdrant_client import QdrantClient as QdrantClientBase
    from qdrant_client.http import models
    from qdrant_client.http.models import (
        Distance, VectorParams, CollectionInfo, PointStruct, 
        Filter, FieldCondition, MatchValue, MatchAny, Range
    )
except ImportError:
    raise ImportError(
        "qdrant-client not installed. "
        "Install with: pip install qdrant-client"
    )

from ..config import settings, get_qdrant_config
from ..models.scenario import BDDScenario, SearchQuery, Priority, TestType

logger = logging.getLogger(__name__)


class QdrantClient:
    """Enhanced Qdrant client for BDD scenario vector operations."""
    
    def __init__(self):
        """Initialize Qdrant client with configuration."""
        self.config = get_qdrant_config()
        self.client: Optional[QdrantClientBase] = None
        self._connected = False
        
        logger.info(f"Initializing Qdrant client for {self.config['host']}:{self.config['port']}")
    
    async def connect(self) -> bool:
        """Connect to Qdrant database.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            self.client = QdrantClientBase(**self.config)
            
            # Test connection
            collections = self.client.get_collections()
            self._connected = True
            
            logger.info(f"Connected to Qdrant. Found {len(collections.collections)} collections")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to Qdrant: {e}")
            self._connected = False
            return False
    
    def disconnect(self) -> None:
        """Disconnect from Qdrant database."""
        if self.client:
            self.client.close()
            self.client = None
            self._connected = False
            logger.info("Disconnected from Qdrant")
    
    @property
    def is_connected(self) -> bool:
        """Check if client is connected."""
        return self._connected and self.client is not None
    
    def create_collection(
        self, 
        collection_name: str, 
        vector_size: int,
        distance: Distance = Distance.COSINE,
        recreate: bool = False
    ) -> bool:
        """Create a new collection for vector storage.
        
        Args:
            collection_name: Name of the collection
            vector_size: Dimension of vectors (768 for mpnet-base-v2)
            distance: Distance metric for similarity search
            recreate: Whether to recreate if exists
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected:
            logger.error("Client not connected to Qdrant")
            return False
        
        try:
            # Check if collection exists
            collections = self.client.get_collections()
            collection_exists = any(
                col.name == collection_name 
                for col in collections.collections
            )
            
            if collection_exists:
                if recreate:
                    logger.info(f"Deleting existing collection: {collection_name}")
                    self.client.delete_collection(collection_name)
                else:
                    logger.info(f"Collection {collection_name} already exists")
                    return True
            
            # Create collection
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=distance
                )
            )
            
            logger.info(f"Created collection: {collection_name} (size: {vector_size})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create collection {collection_name}: {e}")
            return False
    
    def delete_collection(self, collection_name: str) -> bool:
        """Delete a collection.
        
        Args:
            collection_name: Name of collection to delete
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected:
            logger.error("Client not connected to Qdrant")
            return False
        
        try:
            self.client.delete_collection(collection_name)
            logger.info(f"Deleted collection: {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete collection {collection_name}: {e}")
            return False
    
    def get_collection_info(self, collection_name: str) -> Optional[CollectionInfo]:
        """Get information about a collection.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            Collection info or None if not found
        """
        if not self.is_connected:
            logger.error("Client not connected to Qdrant")
            return None
        
        try:
            return self.client.get_collection(collection_name)
        except Exception as e:
            logger.warning(f"Collection {collection_name} not found: {e}")
            return None
    
    def index_scenario(
        self, 
        collection_name: str,
        scenario: BDDScenario,
        vector: List[float]
    ) -> bool:
        """Index a single BDD scenario with its vector.
        
        Args:
            collection_name: Target collection name
            scenario: BDD scenario to index
            vector: Embedding vector for the scenario
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected:
            logger.error("Client not connected to Qdrant")
            return False
        
        try:
            # Generate unique point ID
            point_id = str(uuid.uuid4())
            
            # Prepare metadata for filtering and search
            metadata = scenario.get_search_metadata()
            
            # Create point
            point = PointStruct(
                id=point_id,
                vector=vector,
                payload=metadata
            )
            
            # Index the point
            self.client.upsert(
                collection_name=collection_name,
                points=[point]
            )
            
            # Update scenario with vector ID
            scenario.vector_id = point_id
            
            logger.debug(f"Indexed scenario {scenario.id} with vector ID {point_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to index scenario {scenario.id}: {e}")
            return False
    
    def index_scenarios_batch(
        self, 
        collection_name: str,
        scenarios: List[BDDScenario],
        vectors: List[List[float]],
        batch_size: int = 100
    ) -> Tuple[int, int]:
        """Index multiple scenarios in batches.
        
        Args:
            collection_name: Target collection name
            scenarios: List of BDD scenarios to index
            vectors: List of embedding vectors
            batch_size: Number of scenarios per batch
            
        Returns:
            Tuple of (successful_count, failed_count)
        """
        if not self.is_connected:
            logger.error("Client not connected to Qdrant")
            return 0, len(scenarios)
        
        if len(scenarios) != len(vectors):
            logger.error("Number of scenarios and vectors must match")
            return 0, len(scenarios)
        
        successful = 0
        failed = 0
        
        # Process in batches
        for i in range(0, len(scenarios), batch_size):
            batch_scenarios = scenarios[i:i + batch_size]
            batch_vectors = vectors[i:i + batch_size]
            
            try:
                # Prepare batch points
                points = []
                for scenario, vector in zip(batch_scenarios, batch_vectors):
                    point_id = str(uuid.uuid4())
                    metadata = scenario.get_search_metadata()
                    
                    point = PointStruct(
                        id=point_id,
                        vector=vector,
                        payload=metadata
                    )
                    points.append(point)
                    scenario.vector_id = point_id
                
                # Batch upsert
                self.client.upsert(
                    collection_name=collection_name,
                    points=points
                )
                
                successful += len(points)
                logger.info(f"Indexed batch {i//batch_size + 1}: {len(points)} scenarios")
                
            except Exception as e:
                failed += len(batch_scenarios)
                logger.error(f"Failed to index batch {i//batch_size + 1}: {e}")
        
        logger.info(f"Batch indexing complete: {successful} successful, {failed} failed")
        return successful, failed
    
    def search_similar_scenarios(
        self,
        collection_name: str,
        query_vector: List[float],
        query_filter: Optional[Dict[str, Any]] = None,
        limit: int = 10,
        score_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar scenarios using vector similarity.
        
        Args:
            collection_name: Collection to search in
            query_vector: Query embedding vector
            query_filter: Optional metadata filters
            limit: Maximum number of results
            score_threshold: Minimum similarity score
            
        Returns:
            List of search results with scenarios and scores
        """
        if not self.is_connected:
            logger.error("Client not connected to Qdrant")
            return []
        
        try:
            # Build Qdrant filter from query filters
            qdrant_filter = self._build_qdrant_filter(query_filter) if query_filter else None
            
            # Perform vector search
            search_results = self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                query_filter=qdrant_filter,
                limit=limit,
                score_threshold=score_threshold,
                with_payload=True,
                with_vectors=False  # Don't return vectors to save bandwidth
            )
            
            # Process results
            results = []
            for result in search_results:
                result_data = {
                    'id': result.id,
                    'score': result.score,
                    'payload': result.payload
                }
                results.append(result_data)
            
            logger.debug(f"Vector search returned {len(results)} results")
            return results
            
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return []
    
    def _build_qdrant_filter(self, filters: Dict[str, Any]) -> Filter:
        """Build Qdrant filter from query filters.
        
        Args:
            filters: Dictionary of filter conditions
            
        Returns:
            Qdrant Filter object
        """
        conditions = []
        
        for key, value in filters.items():
            if isinstance(value, str):
                # Exact match for string values
                condition = FieldCondition(
                    key=key,
                    match=MatchValue(value=value)
                )
                conditions.append(condition)
            
            elif isinstance(value, list):
                # Match any value in list
                condition = FieldCondition(
                    key=key,
                    match=MatchAny(any=value)
                )
                conditions.append(condition)
            
            elif isinstance(value, dict):
                # Handle range queries or special operators
                if '$in' in value:
                    condition = FieldCondition(
                        key=key,
                        match=MatchAny(any=value['$in'])
                    )
                    conditions.append(condition)
                elif '$gte' in value or '$lte' in value:
                    range_condition = Range()
                    if '$gte' in value:
                        range_condition.gte = value['$gte']
                    if '$lte' in value:
                        range_condition.lte = value['$lte']
                    
                    condition = FieldCondition(key=key, range=range_condition)
                    conditions.append(condition)
        
        # Return filter with all conditions (AND logic)
        return Filter(must=conditions) if conditions else None
    
    def get_collection_stats(self, collection_name: str) -> Dict[str, Any]:
        """Get statistics for a collection.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            Dictionary with collection statistics
        """
        if not self.is_connected:
            logger.error("Client not connected to Qdrant")
            return {}
        
        try:
            collection_info = self.client.get_collection(collection_name)
            
            stats = {
                'name': collection_name,
                'vectors_count': collection_info.vectors_count,
                'indexed_vectors_count': collection_info.indexed_vectors_count,
                'points_count': collection_info.points_count,
                'segments_count': collection_info.segments_count,
                'status': collection_info.status,
                'optimizer_status': collection_info.optimizer_status,
                'vector_size': collection_info.config.params.vectors.size,
                'distance_metric': collection_info.config.params.vectors.distance,
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get stats for collection {collection_name}: {e}")
            return {}
    
    def health_check(self) -> Dict[str, Any]:
        """Perform health check on Qdrant connection.
        
        Returns:
            Dictionary with health check results
        """
        health_info = {
            'connected': self.is_connected,
            'host': self.config.get('host', 'unknown'),
            'port': self.config.get('port', 'unknown'),
            'collections': [],
            'total_points': 0,
            'status': 'unknown'
        }
        
        if not self.is_connected:
            health_info['status'] = 'disconnected'
            return health_info
        
        try:
            # Get collections info
            collections_response = self.client.get_collections()
            collections_info = []
            total_points = 0
            
            for collection in collections_response.collections:
                collection_detail = self.client.get_collection(collection.name)
                collection_info = {
                    'name': collection.name,
                    'points_count': collection_detail.points_count,
                    'vectors_count': collection_detail.vectors_count
                }
                collections_info.append(collection_info)
                total_points += collection_detail.points_count or 0
            
            health_info.update({
                'collections': collections_info,
                'total_points': total_points,
                'status': 'healthy'
            })
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            health_info['status'] = f'error: {str(e)}'
        
        return health_info


# Global client instance
_qdrant_client: Optional[QdrantClient] = None


async def get_qdrant_client() -> QdrantClient:
    """Get the global Qdrant client instance."""
    global _qdrant_client
    if _qdrant_client is None:
        _qdrant_client = QdrantClient()
        await _qdrant_client.connect()
    return _qdrant_client


def cleanup_qdrant_client() -> None:
    """Cleanup the global Qdrant client."""
    global _qdrant_client
    if _qdrant_client is not None:
        _qdrant_client.disconnect()
        _qdrant_client = None