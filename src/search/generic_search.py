from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, Range, MatchValue
import uuid

from ..models.generic_models import ScenarioDefinition, SearchResult, SearchQuery
from ..config import settings, get_vector_db_config, get_embedding_config, get_collection_config


class GenericVectorSearch:
    """Generic vector search engine for scenarios - domain agnostic."""
    
    def __init__(self, collection_name: Optional[str] = None):
        """Initialize the generic vector search engine."""
        self.collection_name = collection_name or settings.DEFAULT_COLLECTION
        
        # Initialize embedding model
        embedding_config = get_embedding_config()
        self.embedding_model = SentenceTransformer(embedding_config["model_name"])
        if embedding_config["device"] == "cuda":
            self.embedding_model = self.embedding_model.cuda()
        
        # Initialize vector database client
        db_config = get_vector_db_config()
        self.client = QdrantClient(**db_config)
        
        # Ensure collection exists
        self._ensure_collection_exists()
    
    def _ensure_collection_exists(self) -> None:
        """Create collection if it doesn't exist."""
        try:
            # Check if collection exists
            collections = self.client.get_collections()
            collection_names = [col.name for col in collections.collections]
            
            if self.collection_name not in collection_names:
                # Create collection
                collection_config = get_collection_config(self.collection_name)
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=collection_config["vector_size"],
                        distance=Distance.COSINE
                    )
                )
                print(f"Created collection: {self.collection_name}")
            
        except Exception as e:
            print(f"Error ensuring collection exists: {e}")
            raise
    
    def embed_text(self, text: str) -> List[float]:
        """Generate embedding for text."""
        try:
            embedding = self.embedding_model.encode(text, convert_to_tensor=False)
            return embedding.tolist()
        except Exception as e:
            print(f"Error generating embedding: {e}")
            raise
    
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        try:
            batch_size = settings.BATCH_SIZE
            all_embeddings = []
            
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                embeddings = self.embedding_model.encode(batch, convert_to_tensor=False)
                all_embeddings.extend(embeddings.tolist())
            
            return all_embeddings
        except Exception as e:
            print(f"Error generating batch embeddings: {e}")
            raise
    
    def index_scenario(self, scenario: ScenarioDefinition) -> str:
        """Index a single scenario."""
        try:
            # Generate text for embedding
            scenario_text = scenario.get_full_text(include_tags=True, include_feature_info=True)
            
            # Generate embedding
            embedding = self.embed_text(scenario_text)
            
            # Prepare metadata
            metadata = scenario.get_metadata_dict()
            
            # Create point
            point_id = str(uuid.uuid4())
            point = PointStruct(
                id=point_id,
                vector=embedding,
                payload=metadata
            )
            
            # Index in vector database
            self.client.upsert(
                collection_name=self.collection_name,
                points=[point]
            )
            
            return point_id
            
        except Exception as e:
            print(f"Error indexing scenario '{scenario.title}': {e}")
            raise
    
    def index_scenarios(self, scenarios: List[ScenarioDefinition]) -> List[str]:
        """Index multiple scenarios in batch."""
        try:
            # Generate embeddings
            texts = [s.get_full_text(include_tags=True, include_feature_info=True) for s in scenarios]
            embeddings = self.embed_texts(texts)
            
            # Create points
            points = []
            point_ids = []
            
            for scenario, embedding in zip(scenarios, embeddings):
                point_id = str(uuid.uuid4())
                point_ids.append(point_id)
                
                metadata = scenario.get_metadata_dict()
                point = PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload=metadata
                )
                points.append(point)
            
            # Batch upsert
            batch_size = settings.BATCH_SIZE
            for i in range(0, len(points), batch_size):
                batch = points[i:i + batch_size]
                self.client.upsert(
                    collection_name=self.collection_name,
                    points=batch
                )
            
            print(f"Indexed {len(scenarios)} scenarios successfully")
            return point_ids
            
        except Exception as e:
            print(f"Error indexing scenarios: {e}")
            raise
    
    def search(self, query: SearchQuery) -> List[SearchResult]:
        """Search for scenarios."""
        try:
            # Generate query embedding
            query_embedding = self.embed_text(query.text)
            
            # Build filter
            search_filter = self._build_filter(query)
            
            # Perform vector search
            search_results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                query_filter=search_filter,
                limit=min(query.limit, settings.MAX_SEARCH_RESULTS),
                score_threshold=query.min_score
            )
            
            # Convert to SearchResult objects
            results = []
            for i, result in enumerate(search_results):
                scenario = self._payload_to_scenario(result.payload)
                search_result = SearchResult(
                    scenario=scenario,
                    score=result.score,
                    rank=i + 1,
                    metadata={"vector_id": result.id}
                )
                results.append(search_result)
            
            # Apply reranking if enabled
            if settings.ENABLE_RERANKING and len(results) > 1:
                results = self._rerank_results(results, query)
            
            return results[:query.limit]
            
        except Exception as e:
            print(f"Error searching scenarios: {e}")
            raise
    
    def _build_filter(self, query: SearchQuery) -> Optional[Filter]:
        """Build Qdrant filter from search query."""
        conditions = []
        
        # Tag filters
        if query.tags:
            for tag in query.tags:
                conditions.append(
                    FieldCondition(
                        key="all_tags",
                        match=MatchValue(value=tag)
                    )
                )
        
        # Category filter
        if query.category:
            conditions.append(
                FieldCondition(
                    key="category",
                    match=MatchValue(value=query.category)
                )
            )
        
        # Priority filter
        if query.priority:
            conditions.append(
                FieldCondition(
                    key="priority",
                    match=MatchValue(value=query.priority)
                )
            )
        
        # Complexity filter
        if query.complexity:
            conditions.append(
                FieldCondition(
                    key="complexity",
                    match=MatchValue(value=query.complexity)
                )
            )
        
        # Feature name filter
        if query.feature_name:
            conditions.append(
                FieldCondition(
                    key="feature_name",
                    match=MatchValue(value=query.feature_name)
                )
            )
        
        # Custom filters
        for field, value in query.custom_filters.items():
            if isinstance(value, list):
                for v in value:
                    conditions.append(
                        FieldCondition(
                            key=field,
                            match=MatchValue(value=v)
                        )
                    )
            else:
                conditions.append(
                    FieldCondition(
                        key=field,
                        match=MatchValue(value=value)
                    )
                )
        
        if conditions:
            return Filter(must=conditions)
        
        return None
    
    def _payload_to_scenario(self, payload: Dict[str, Any]) -> ScenarioDefinition:
        """Convert Qdrant payload back to ScenarioDefinition."""
        # Reconstruct steps from stored data
        steps = []
        if "steps" in payload:
            from ..models.generic_models import StepDefinition
            for step_data in payload["steps"]:
                step = StepDefinition(
                    keyword=step_data.get("keyword", ""),
                    text=step_data.get("text", ""),
                    line_number=step_data.get("line_number", 0),
                    arguments=step_data.get("arguments", [])
                )
                steps.append(step)
        
        # Create scenario from payload
        scenario = ScenarioDefinition(
            id=payload.get("id", ""),
            title=payload.get("title", ""),
            description=payload.get("description"),
            steps=steps,
            tags=payload.get("tags", []),
            feature_tags=payload.get("feature_tags", []),
            feature_name=payload.get("feature_name", ""),
            feature_description=payload.get("feature_description"),
            file_path=payload.get("file_path", ""),
            line_number=payload.get("line_number", 0),
            category=payload.get("category"),
            priority=payload.get("priority", "medium"),
            complexity=payload.get("complexity", "medium"),
            author=payload.get("author"),
            version=payload.get("version"),
            custom_attributes=payload.get("custom_attributes", {})
        )
        
        return scenario
    
    def _rerank_results(self, results: List[SearchResult], query: SearchQuery) -> List[SearchResult]:
        """Apply reranking to improve result relevance."""
        try:
            for result in results:
                # Calculate reranking score components
                semantic_score = result.score  # Original vector similarity
                
                # Tag match score
                tag_score = self._calculate_tag_match_score(result.scenario, query.tags or [])
                
                # Priority score (higher priority = higher score)
                priority_score = self._get_priority_score(result.scenario.priority)
                
                # Complexity preference (configurable)
                complexity_score = self._get_complexity_score(result.scenario.complexity)
                
                # Feature match score
                feature_score = self._calculate_feature_match_score(result.scenario, query.feature_name)
                
                # Combined reranking score
                rerank_score = (
                    settings.SEMANTIC_SIMILARITY_WEIGHT * semantic_score +
                    settings.TAG_MATCH_WEIGHT * tag_score +
                    settings.PRIORITY_WEIGHT * priority_score +
                    settings.COMPLEXITY_WEIGHT * complexity_score +
                    settings.FUNCTIONAL_AREA_WEIGHT * feature_score
                )
                
                # Store reranking details in metadata
                result.metadata.update({
                    "rerank_score": rerank_score,
                    "semantic_score": semantic_score,
                    "tag_score": tag_score,
                    "priority_score": priority_score,
                    "complexity_score": complexity_score,
                    "feature_score": feature_score,
                })
                
                # Update result score
                result.score = rerank_score
            
            # Resort by new scores
            results.sort(key=lambda x: x.score, reverse=True)
            
            # Update ranks
            for i, result in enumerate(results):
                result.rank = i + 1
            
            return results
            
        except Exception as e:
            print(f"Error during reranking: {e}")
            return results  # Return original results if reranking fails
    
    def _calculate_tag_match_score(self, scenario: ScenarioDefinition, query_tags: List[str]) -> float:
        """Calculate tag matching score."""
        if not query_tags:
            return 0.5  # Neutral score when no tags specified
        
        scenario_tags = [tag.lower() for tag in scenario.get_all_tags()]
        query_tags_lower = [tag.lower() for tag in query_tags]
        
        if not scenario_tags:
            return 0.0
        
        matches = sum(1 for tag in query_tags_lower if tag in scenario_tags)
        return matches / len(query_tags)
    
    def _get_priority_score(self, priority: str) -> float:
        """Get priority score."""
        priority_scores = {
            "critical": 1.0,
            "high": 0.8,
            "medium": 0.5,
            "low": 0.2
        }
        return priority_scores.get(priority.lower(), 0.5)
    
    def _get_complexity_score(self, complexity: str) -> float:
        """Get complexity score (configurable preference)."""
        # Default: prefer medium complexity
        complexity_scores = {
            "simple": 0.7,
            "medium": 1.0,
            "complex": 0.6
        }
        return complexity_scores.get(complexity.lower(), 0.5)
    
    def _calculate_feature_match_score(self, scenario: ScenarioDefinition, query_feature: Optional[str]) -> float:
        """Calculate feature name matching score."""
        if not query_feature:
            return 0.5  # Neutral score when no feature specified
        
        if not scenario.feature_name:
            return 0.0
        
        # Exact match
        if scenario.feature_name.lower() == query_feature.lower():
            return 1.0
        
        # Partial match
        if query_feature.lower() in scenario.feature_name.lower():
            return 0.7
        
        if scenario.feature_name.lower() in query_feature.lower():
            return 0.7
        
        return 0.0
    
    def clear_collection(self) -> None:
        """Clear all scenarios from the collection."""
        try:
            # Delete and recreate collection
            self.client.delete_collection(self.collection_name)
            self._ensure_collection_exists()
            print(f"Cleared collection: {self.collection_name}")
        except Exception as e:
            print(f"Error clearing collection: {e}")
            raise
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the collection."""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                "name": self.collection_name,
                "status": info.status,
                "vectors_count": info.vectors_count,
                "segments_count": info.segments_count,
                "points_count": info.points_count,
            }
        except Exception as e:
            print(f"Error getting collection info: {e}")
            return {}
    
    def get_scenario_by_id(self, scenario_id: str) -> Optional[ScenarioDefinition]:
        """Get a scenario by its ID."""
        try:
            # Search for the scenario by ID in metadata
            results = self.client.scroll(
                collection_name=self.collection_name,
                scroll_filter=Filter(
                    must=[
                        FieldCondition(
                            key="id",
                            match=MatchValue(value=scenario_id)
                        )
                    ]
                ),
                limit=1
            )
            
            if results[0]:  # points
                point = results[0][0]
                return self._payload_to_scenario(point.payload)
            
            return None
            
        except Exception as e:
            print(f"Error getting scenario by ID: {e}")
            return None


# Factory function
def create_vector_search(collection_name: Optional[str] = None) -> GenericVectorSearch:
    """Create a vector search instance."""
    return GenericVectorSearch(collection_name=collection_name)