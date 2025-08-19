import numpy as np
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict
import math

from ..models.scenario import BDDScenario, SearchResult, SearchQuery, Priority, TestType
from ..config import settings

logger = logging.getLogger(__name__)


@dataclass
class RankingFeatures:
    """Container for ranking features extracted from a scenario."""
    semantic_score: float = 0.0
    tag_match_score: float = 0.0
    priority_score: float = 0.0
    complexity_score: float = 0.0
    functional_area_score: float = 0.0
    diversity_penalty: float = 0.0
    cross_encoder_score: Optional[float] = None
    
    def get_weighted_score(self) -> float:
        """Calculate final weighted score."""
        total_score = (
            self.semantic_score * settings.SEMANTIC_SIMILARITY_WEIGHT +
            self.tag_match_score * settings.TAG_MATCH_WEIGHT +
            self.priority_score * settings.PRIORITY_WEIGHT +
            self.complexity_score * settings.COMPLEXITY_WEIGHT +
            self.functional_area_score * settings.FUNCTIONAL_AREA_WEIGHT
        )
        
        # Apply diversity penalty if enabled
        if settings.ENABLE_DIVERSITY_RERANK:
            total_score -= self.diversity_penalty * settings.DIVERSITY_LAMBDA
        
        # Use cross-encoder score if available
        if self.cross_encoder_score is not None and settings.ENABLE_CROSS_ENCODER_RERANK:
            total_score = (total_score * 0.7) + (self.cross_encoder_score * 0.3)
        
        return max(0.0, min(1.0, total_score))


class ResultRanker:
    """Advanced reranking system for BDD scenario search results."""
    
    def __init__(self):
        """Initialize the result ranker."""
        self.cross_encoder = None
        self._load_cross_encoder()
    
    def _load_cross_encoder(self) -> None:
        """Load cross-encoder model for advanced reranking."""
        if settings.ENABLE_CROSS_ENCODER_RERANK:
            try:
                from sentence_transformers import CrossEncoder
                self.cross_encoder = CrossEncoder(settings.CROSS_ENCODER_MODEL)
                logger.info(f"Loaded cross-encoder: {settings.CROSS_ENCODER_MODEL}")
            except ImportError:
                logger.warning("CrossEncoder not available, skipping cross-encoder reranking")
                self.cross_encoder = None
    
    def rerank_results(
        self, 
        query: SearchQuery, 
        results: List[SearchResult]
    ) -> List[SearchResult]:
        """Apply advanced reranking to search results.
        
        Args:
            query: Original search query
            results: Initial search results to rerank
            
        Returns:
            Reranked search results
        """
        if not settings.ENABLE_RERANKING or not results:
            return results
        
        logger.debug(f"Reranking {len(results)} results for query: '{query.text}'")
        
        # Extract ranking features for all results
        ranking_features = []
        for result in results:
            features = self._extract_ranking_features(query, result)
            ranking_features.append(features)
        
        # Apply diversity reranking if enabled
        if settings.ENABLE_DIVERSITY_RERANK:
            self._apply_diversity_reranking(results, ranking_features)
        
        # Apply cross-encoder reranking if enabled
        if settings.ENABLE_CROSS_ENCODER_RERANK and self.cross_encoder:
            self._apply_cross_encoder_reranking(query, results, ranking_features)
        
        # Calculate final scores and rerank
        reranked_results = []
        for result, features in zip(results, ranking_features):
            final_score = features.get_weighted_score()
            reranked_result = SearchResult(
                scenario=result.scenario,
                score=final_score,
                rank=0  # Will be set after sorting
            )
            reranked_results.append(reranked_result)
        
        # Sort by final score
        reranked_results.sort(key=lambda x: x.score, reverse=True)
        
        # Update ranks and limit results
        final_results = []
        for i, result in enumerate(reranked_results[:settings.FINAL_RESULTS_LIMIT]):
            result.rank = i + 1
            final_results.append(result)
        
        logger.info(
            f"Reranked {len(results)} -> {len(final_results)} results. "
            f"Top score: {final_results[0].score:.3f}" if final_results else "No results"
        )
        
        return final_results
    
    def _extract_ranking_features(
        self, 
        query: SearchQuery, 
        result: SearchResult
    ) -> RankingFeatures:
        """Extract ranking features from a search result."""
        scenario = result.scenario
        features = RankingFeatures()
        
        # 1. Semantic similarity score (from vector search)
        features.semantic_score = result.score
        
        # 2. Tag match score
        features.tag_match_score = self._calculate_tag_match_score(query, scenario)
        
        # 3. Priority score
        features.priority_score = self._calculate_priority_score(query, scenario)
        
        # 4. Complexity score
        features.complexity_score = self._calculate_complexity_score(query, scenario)
        
        # 6. Functional area score
        features.functional_area_score = self._calculate_functional_area_score(query, scenario)
        
        return features
    
    def _calculate_tag_match_score(self, query: SearchQuery, scenario: BDDScenario) -> float:
        """Calculate tag-based relevance score."""
        if not query.tags:
            return 0.5  # Neutral score when no tag preference
        
        scenario_tags = set(tag.lower() for tag in scenario.tags)
        query_tags = set(tag.lower() for tag in query.tags)
        
        if not scenario_tags:
            return 0.3  # Lower score for scenarios without tags
        
        # Calculate Jaccard similarity
        intersection = len(scenario_tags.intersection(query_tags))
        union = len(scenario_tags.union(query_tags))
        
        if union == 0:
            return 0.5
        
        jaccard_score = intersection / union
        
        # Boost score for exact matches
        exact_matches = len(query_tags.intersection(scenario_tags))
        boost = min(0.3, exact_matches * 0.1)
        
        return min(1.0, jaccard_score + boost)
    
    def _calculate_priority_score(self, query: SearchQuery, scenario: BDDScenario) -> float:
        """Calculate priority-based score."""
        if not query.priority:
            return 0.5  # Neutral when no preference
        
        priority_weights = {
            Priority.HIGH: 1.0,
            Priority.MEDIUM: 0.7,
            Priority.LOW: 0.4
        }
        
        if query.priority == scenario.priority:
            return 1.0  # Exact match
        
        # Give higher scores to higher priority scenarios
        query_weight = priority_weights.get(query.priority, 0.5)
        scenario_weight = priority_weights.get(scenario.priority, 0.5)
        
        # Prefer higher priority scenarios when query priority is high
        if query.priority == Priority.HIGH and scenario.priority in [Priority.MEDIUM, Priority.HIGH]:
            return 0.8
        elif query.priority == Priority.MEDIUM and scenario.priority != Priority.LOW:
            return 0.7
        
        return scenario_weight * 0.6
    
    def _calculate_complexity_score(self, query: SearchQuery, scenario: BDDScenario) -> float:
        """Calculate complexity matching score."""
        # Extract complexity indicators from query text
        query_text = query.text.lower()
        step_count = len(scenario.given_steps + scenario.when_steps + scenario.then_steps)
        
        # Complexity indicators in query
        complex_indicators = ['complex', 'multiple', 'integrated', 'end-to-end', 'workflow']
        simple_indicators = ['simple', 'basic', 'single', 'individual']
        
        query_suggests_complex = any(indicator in query_text for indicator in complex_indicators)
        query_suggests_simple = any(indicator in query_text for indicator in simple_indicators)
        
        # Scenario complexity based on step count
        if step_count >= 8:
            scenario_complexity = 'high'
        elif step_count >= 4:
            scenario_complexity = 'medium'
        else:
            scenario_complexity = 'low'
        
        # Match complexity preferences
        if query_suggests_complex and scenario_complexity == 'high':
            return 1.0
        elif query_suggests_simple and scenario_complexity == 'low':
            return 1.0
        elif not query_suggests_complex and not query_suggests_simple:
            return 0.5  # Neutral when no complexity preference
        
        # Partial matches
        complexity_scores = {
            ('complex', 'medium'): 0.7,
            ('simple', 'medium'): 0.6,
            ('complex', 'low'): 0.3,
            ('simple', 'high'): 0.3,
        }
        
        query_pref = 'complex' if query_suggests_complex else 'simple'
        return complexity_scores.get((query_pref, scenario_complexity), 0.4)
    
    def _calculate_functional_area_score(self, query: SearchQuery, scenario: BDDScenario) -> float:
        """Calculate functional area relevance score."""
        # Extract functional areas from scenario tags and content
        scenario_text = f"{scenario.name} {scenario.description or ''}".lower()
        query_text = query.text.lower()
        
        # Functional area keywords
        functional_areas = {
            'login': ['login', 'signin', 'authenticate', 'credential'],
            'logout': ['logout', 'signout', 'logoff'],
            'products': ['product', 'item', 'catalog', 'inventory'],
            'cart': ['cart', 'basket', 'add to cart', 'shopping'],
            'checkout': ['checkout', 'purchase', 'payment', 'billing'],
            'navigation': ['navigate', 'menu', 'link', 'page'],
            'search': ['search', 'filter', 'find'],
        }
        
        # Find areas mentioned in query
        query_areas = set()
        for area, keywords in functional_areas.items():
            if any(keyword in query_text for keyword in keywords):
                query_areas.add(area)
        
        # Find areas in scenario
        scenario_areas = set()
        for area, keywords in functional_areas.items():
            if any(keyword in scenario_text for keyword in keywords):
                scenario_areas.add(area)
        
        if not query_areas:
            return 0.5  # Neutral when no functional area detected in query
        
        if not scenario_areas:
            return 0.3  # Lower score when scenario has no clear functional area
        
        # Calculate overlap
        overlap = len(query_areas.intersection(scenario_areas))
        total_query_areas = len(query_areas)
        
        return min(1.0, overlap / total_query_areas + 0.2)
    
    def _apply_diversity_reranking(
        self, 
        results: List[SearchResult], 
        ranking_features: List[RankingFeatures]
    ) -> None:
        """Apply diversity-based reranking to promote result variety."""
        if len(results) <= 1:
            return
        
        # Group results by feature categories for diversity
        feature_groups = defaultdict(list)
        device_groups = defaultdict(list)
        priority_groups = defaultdict(list)
        area_groups = defaultdict(list)
        
        for i, result in enumerate(results):
            scenario = result.scenario
            
            # Group by device type
            device_groups[scenario.device_type].append(i)
            
            # Group by priority
            priority_groups[scenario.priority].append(i)
            
            # Group by functional area (simplified)
            area_key = scenario.feature_name.split()[0].lower() if scenario.feature_name else 'other'
            area_groups[area_key].append(i)
        
        # Apply diversity penalty to over-represented groups
        for i, features in enumerate(ranking_features):
            scenario = results[i].scenario
            penalty = 0.0
            
            # Device type diversity
            device_count = len(device_groups[scenario.device_type])
            if device_count > len(results) * 0.6:  # Over-represented
                penalty += 0.1 * (device_count / len(results))
            
            # Priority diversity
            priority_count = len(priority_groups[scenario.priority])
            if priority_count > len(results) * 0.7:
                penalty += 0.05 * (priority_count / len(results))
            
            # Apply penalty based on rank position
            rank_factor = (i + 1) / len(results)  # Higher penalty for lower-ranked items
            features.diversity_penalty = penalty * rank_factor
    
    def _apply_cross_encoder_reranking(
        self,
        query: SearchQuery,
        results: List[SearchResult],
        ranking_features: List[RankingFeatures]
    ) -> None:
        """Apply cross-encoder based reranking."""
        if not self.cross_encoder:
            return
        
        try:
            # Prepare query-scenario pairs for cross-encoder
            pairs = []
            for result in results:
                scenario_text = result.scenario.get_full_text()
                pairs.append([query.text, scenario_text])
            
            # Get cross-encoder scores
            if pairs:
                scores = self.cross_encoder.predict(pairs)
                
                # Update ranking features with cross-encoder scores
                for i, score in enumerate(scores):
                    ranking_features[i].cross_encoder_score = float(score)
            
        except Exception as e:
            logger.warning(f"Cross-encoder reranking failed: {e}")
    
    def get_ranking_explanation(
        self, 
        query: SearchQuery, 
        result: SearchResult
    ) -> Dict[str, Any]:
        """Get detailed explanation of ranking factors."""
        features = self._extract_ranking_features(query, result)
        
        return {
            'final_score': features.get_weighted_score(),
            'components': {
                'semantic_similarity': {
                    'score': features.semantic_score,
                    'weight': settings.SEMANTIC_SIMILARITY_WEIGHT,
                    'contribution': features.semantic_score * settings.SEMANTIC_SIMILARITY_WEIGHT
                },
                'tag_match': {
                    'score': features.tag_match_score,
                    'weight': settings.TAG_MATCH_WEIGHT,
                    'contribution': features.tag_match_score * settings.TAG_MATCH_WEIGHT
                },
                'priority': {
                    'score': features.priority_score,
                    'weight': settings.PRIORITY_WEIGHT,
                    'contribution': features.priority_score * settings.PRIORITY_WEIGHT
                },
                'complexity': {
                    'score': features.complexity_score,
                    'weight': settings.COMPLEXITY_WEIGHT,
                    'contribution': features.complexity_score * settings.COMPLEXITY_WEIGHT
                },
                'functional_area': {
                    'score': features.functional_area_score,
                    'weight': settings.FUNCTIONAL_AREA_WEIGHT,
                    'contribution': features.functional_area_score * settings.FUNCTIONAL_AREA_WEIGHT
                }
            },
            'penalties': {
                'diversity_penalty': features.diversity_penalty if settings.ENABLE_DIVERSITY_RERANK else 0.0,
            },
            'enhancements': {
                'cross_encoder_score': features.cross_encoder_score if settings.ENABLE_CROSS_ENCODER_RERANK else None,
            }
        }