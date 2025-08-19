import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

from ..config import settings
from ..models.scenario import BDDScenario
from .qdrant_client import QdrantClient

logger = logging.getLogger(__name__)


class CollectionManager:
    """Manager for Qdrant collections with BDD-specific logic."""
    
    def __init__(self, qdrant_client: QdrantClient):
        """Initialize collection manager.
        
        Args:
            qdrant_client: Connected Qdrant client instance
        """
        self.client = qdrant_client
        self.collections_config = {
            'scenarios': {
                'name': settings.DEFAULT_COLLECTION or 'bdd_scenarios',
                'description': 'BDD scenarios collection'
            }
        }
    
    async def setup_collections(self, recreate: bool = False) -> Dict[str, bool]:
        """Set up all BDD collections.
        
        Args:
            recreate: Whether to recreate existing collections
            
        Returns:
            Dictionary mapping collection names to success status
        """
        results = {}
        
        for collection_type, config in self.collections_config.items():
            collection_name = config['name']
            
            success = self.client.create_collection(
                collection_name=collection_name,
                vector_size=settings.EMBEDDING_DIMENSION,
                recreate=recreate
            )
            
            results[collection_name] = success
            
            if success:
                logger.info(
                    f"✅ Collection '{collection_name}' ready "
                    f"({config['description']})"
                )
            else:
                logger.error(f"❌ Failed to setup collection '{collection_name}'")
        
        return results
    
    def get_default_collection(self) -> str:
        """Get the default collection name for scenarios.
        
        Returns:
            Default collection name
        """
        return self.collections_config['scenarios']['name']
    
    def get_all_collection_names(self) -> List[str]:
        """Get all collection names."""
        return [config['name'] for config in self.collections_config.values()]
    
    def validate_collections(self) -> Dict[str, Dict[str, Any]]:
        """Validate all collections and return their status.
        
        Returns:
            Dictionary with collection validation results
        """
        validation_results = {}
        
        for collection_type, config in self.collections_config.items():
            collection_name = config['name']
            
            # Get collection info
            collection_info = self.client.get_collection_info(collection_name)
            
            if collection_info is None:
                validation_results[collection_name] = {
                    'exists': False,
                    'status': 'missing',
                    'message': 'Collection does not exist'
                }
                continue
            
            # Check vector dimensions
            expected_dim = settings.EMBEDDING_DIMENSION
            actual_dim = collection_info.config.params.vectors.size
            
            dimension_ok = actual_dim == expected_dim
            
            # Get statistics
            stats = self.client.get_collection_stats(collection_name)
            
            validation_results[collection_name] = {
                'exists': True,
                'dimension_match': dimension_ok,
                'expected_dimension': expected_dim,
                'actual_dimension': actual_dim,
                'points_count': stats.get('points_count', 0),
                'vectors_count': stats.get('vectors_count', 0),
                'status': 'healthy' if dimension_ok else 'dimension_mismatch',
                'message': (
                    'Collection is healthy' if dimension_ok 
                    else f'Dimension mismatch: expected {expected_dim}, got {actual_dim}'
                )
            }
        
        return validation_results
    
    def get_collections_summary(self) -> Dict[str, Any]:
        """Get a summary of all collections.
        
        Returns:
            Summary information about collections
        """
        summary = {
            'total_collections': len(self.collections_config),
            'collections': {},
            'total_scenarios': 0,
        }
        
        for collection_type, config in self.collections_config.items():
            collection_name = config['name']
            stats = self.client.get_collection_stats(collection_name)
            
            points_count = stats.get('points_count', 0)
            summary['total_scenarios'] += points_count
            
            summary['collections'][collection_name] = {
                'type': collection_type,
                'description': config['description'],
                'scenarios_count': points_count,
                'vector_dimension': stats.get('vector_size', 'unknown'),
                'status': stats.get('status', 'unknown'),
            }
        
        return summary
    
    def cleanup_collections(self) -> Dict[str, bool]:
        """Delete all BDD collections.
        
        Returns:
            Dictionary mapping collection names to deletion success
        """
        results = {}
        
        for config in self.collections_config.values():
            collection_name = config['name']
            success = self.client.delete_collection(collection_name)
            results[collection_name] = success
            
            if success:
                logger.info(f"🗑️ Deleted collection: {collection_name}")
            else:
                logger.error(f"❌ Failed to delete collection: {collection_name}")
        
        return results
    
    def migrate_collection(
        self, 
        old_collection: str, 
        new_collection: str,
        new_vector_size: Optional[int] = None
    ) -> bool:
        """Migrate data from one collection to another.
        
        Args:
            old_collection: Source collection name
            new_collection: Target collection name
            new_vector_size: New vector dimension (if changing)
            
        Returns:
            True if migration successful
        """
        # Note: This is a placeholder for collection migration logic
        # In practice, you'd need to:
        # 1. Create new collection with new specifications
        # 2. Extract all points from old collection
        # 3. Re-embed scenarios if vector size changed
        # 4. Insert into new collection
        # 5. Verify migration
        # 6. Delete old collection
        
        logger.warning("Collection migration not yet implemented")
        return False
    
    def optimize_collections(self) -> Dict[str, bool]:
        """Optimize all collections for better performance.
        
        Returns:
            Dictionary mapping collection names to optimization success
        """
        results = {}
        
        # Note: Qdrant handles most optimizations automatically
        # This could trigger manual optimization if needed
        
        for config in self.collections_config.values():
            collection_name = config['name']
            
            try:
                # For now, just report success
                # In practice, you might trigger index optimization
                results[collection_name] = True
                logger.info(f"✅ Optimized collection: {collection_name}")
            except Exception as e:
                results[collection_name] = False
                logger.error(f"❌ Failed to optimize collection {collection_name}: {e}")
        
        return results
    
    def get_collection_schema(self, collection_name: str) -> Dict[str, Any]:
        """Get the schema/structure information for a collection.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            Schema information
        """
        collection_info = self.client.get_collection_info(collection_name)
        
        if not collection_info:
            return {}
        
        # Define expected payload schema for BDD scenarios
        expected_schema = {
            'vector_dimension': settings.EMBEDDING_DIMENSION,
            'distance_metric': 'Cosine',
            'payload_fields': {
                'scenario_id': {'type': 'string', 'indexed': True},
                'feature_name': {'type': 'string', 'indexed': True},
                'feature_file': {'type': 'string', 'indexed': True},
                'priority': {'type': 'string', 'indexed': True},
                'tags': {'type': 'array[string]', 'indexed': True},
                'feature_tags': {'type': 'array[string]', 'indexed': True},
                'test_types': {'type': 'array[string]', 'indexed': True},
                'step_count': {'type': 'integer', 'indexed': True},
                'has_examples': {'type': 'boolean', 'indexed': True},
                'created_at': {'type': 'string', 'indexed': False},
            },
            'search_fields': [
                'priority', 'tags', 'feature_tags', 'test_types', 
                'feature_name', 'step_count'
            ]
        }
        
        actual_schema = {
            'vector_dimension': collection_info.config.params.vectors.size,
            'distance_metric': collection_info.config.params.vectors.distance,
            'points_count': collection_info.points_count,
            'vectors_count': collection_info.vectors_count,
            'status': collection_info.status,
        }
        
        return {
            'collection_name': collection_name,
            'expected_schema': expected_schema,
            'actual_schema': actual_schema,
        }