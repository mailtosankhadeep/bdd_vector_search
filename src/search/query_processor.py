import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field

from ..models.scenario import SearchQuery, Priority, TestType

logger = logging.getLogger(__name__)


@dataclass
class ProcessedQuery:
    """Container for processed search query with enhanced metadata."""
    original_text: str
    processed_text: str
    enhanced_query: str
    extracted_entities: Dict[str, List[str]]
    inferred_filters: Dict[str, Any]
    query_intent: str
    tags: List[str] = field(default_factory=list)
    device_preference: Optional[str] = None
    complexity_hint: Optional[str] = None
    functional_areas: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        if self.functional_areas is None:
            self.functional_areas = []
        if not self.enhanced_query:
            self.enhanced_query = self.processed_text


class QueryProcessor:
    """Advanced query processing for BDD scenario search."""
    
    # Intent classification patterns
    INTENT_PATTERNS = {
        'find_scenario': [
            r'find.*scenario', r'search.*test', r'look.*for', r'show.*me',
            r'get.*test', r'what.*tests?'
        ],
        'find_similar': [
            r'similar.*to', r'like.*this', r'related.*to', r'comparable'
        ],
        'find_by_area': [
            r'(login|cart|checkout|payment|product)', r'authentication',
            r'shopping', r'purchase'
        ],
        'find_by_device': [
            r'(mobile|desktop|tablet)', r'phone', r'computer', r'device'
        ],
        'find_by_complexity': [
            r'(simple|complex|basic|advanced)', r'easy', r'complicated'
        ]
    }
    
    # Functional area keywords
    FUNCTIONAL_AREAS = {
        'authentication': ['login', 'signin', 'authenticate', 'credential', 'password', 'username'],
        'logout': ['logout', 'signout', 'logoff', 'sign out'],
        'products': ['product', 'item', 'catalog', 'inventory', 'browse', 'listing'],
        'shopping_cart': ['cart', 'basket', 'add to cart', 'shopping', 'remove from cart'],
        'checkout': ['checkout', 'purchase', 'payment', 'billing', 'order', 'buy'],
        'navigation': ['navigate', 'menu', 'link', 'page', 'go to', 'visit'],
        'search_filter': ['search', 'filter', 'find', 'query', 'sort'],
        'user_management': ['profile', 'account', 'user settings', 'personal'],
        'security': ['security', 'unauthorized', 'permission', 'access'],
        'performance': ['load', 'speed', 'response', 'performance', 'fast', 'slow'],
        'mobile_gestures': ['swipe', 'tap', 'touch', 'pinch', 'scroll', 'gesture'],
        'accessibility': ['keyboard', 'screen reader', 'accessibility', 'aria', 'focus'],
    }
    
    # Priority indicators
    PRIORITY_INDICATORS = {
        Priority.HIGH: ['critical', 'urgent', 'important', 'high', 'priority', 'must'],
        Priority.MEDIUM: ['medium', 'normal', 'standard', 'regular'],
        Priority.LOW: ['low', 'nice to have', 'optional', 'minor']
    }
    
    # Test type indicators
    TEST_TYPE_INDICATORS = {
        TestType.POSITIVE: ['valid', 'successful', 'correct', 'positive', 'happy path'],
        TestType.NEGATIVE: ['invalid', 'error', 'fail', 'wrong', 'negative', 'sad path'],
        TestType.SECURITY: ['security', 'unauthorized', 'hack', 'vulnerability', 'xss', 'injection'],
        TestType.PERFORMANCE: ['performance', 'load', 'speed', 'response time', 'benchmark'],
        TestType.ACCESSIBILITY: ['accessibility', 'a11y', 'screen reader', 'keyboard', 'focus'],
        TestType.SMOKE: ['smoke', 'basic', 'quick', 'sanity', 'basic functionality']
    }
    
    # Complexity indicators
    COMPLEXITY_INDICATORS = {
        'high': ['complex', 'multiple', 'integrated', 'end-to-end', 'workflow', 'comprehensive'],
        'medium': ['standard', 'typical', 'normal', 'regular'],
        'low': ['simple', 'basic', 'single', 'individual', 'quick', 'minimal']
    }
    
    def __init__(self):
        """Initialize the query processor."""
        pass
    
    def process_query(self, query: SearchQuery) -> ProcessedQuery:
        """Process and enhance a search query.
        
        Args:
            query: Original search query
            
        Returns:
            Enhanced processed query with extracted metadata
        """
        logger.debug(f"Processing query: '{query.text}'")
        
        # Clean and normalize query text
        processed_text = self._clean_query_text(query.text)
        
        # Extract entities and metadata
        extracted_entities = self._extract_entities(processed_text)
        
        # Infer additional filters from query text
        inferred_filters = self._infer_filters(processed_text, query)
        
        # Classify query intent
        query_intent = self._classify_intent(processed_text)
        
        # Extract complexity hints
        complexity_hint = self._extract_complexity_hint(processed_text)
        
        # Extract functional areas
        functional_areas = self._extract_functional_areas(processed_text)
        
        processed_query = ProcessedQuery(
            original_text=query.text,
            processed_text=processed_text,
            enhanced_query=processed_text,  # Add this field
            extracted_entities=extracted_entities,
            inferred_filters=inferred_filters,
            query_intent=query_intent,
            tags=extracted_entities.get('tags', []),  # Add this field
            device_preference=inferred_filters.get('device_type'),  # Add this field
            complexity_hint=complexity_hint,
            functional_areas=functional_areas
        )
        
        logger.debug(
            f"Processed query - Intent: {query_intent}, "
            f"Areas: {functional_areas}, "
            f"Inferred filters: {list(inferred_filters.keys())}"
        )
        
        return processed_query
    
    def enhance_query_with_synonyms(self, query_text: str) -> str:
        """Enhance query with domain-specific synonyms."""
        # BDD/Testing domain synonyms
        synonyms = {
            'test': ['scenario', 'case', 'validation'],
            'user': ['customer', 'person', 'actor'],
            'click': ['tap', 'select', 'activate'],
            'enter': ['input', 'type', 'fill'],
            'verify': ['check', 'validate', 'confirm'],
            'page': ['screen', 'view', 'interface'],
            'button': ['link', 'control', 'element'],
            'login': ['signin', 'authenticate', 'logon'],
            'cart': ['basket', 'shopping cart'],
            'purchase': ['buy', 'order', 'checkout']
        }
        
        enhanced_text = query_text.lower()
        
        for term, alternatives in synonyms.items():
            if term in enhanced_text:
                # Add alternatives to expand search
                enhanced_text += ' ' + ' '.join(alternatives)
        
        return enhanced_text
    
    def _clean_query_text(self, text: str) -> str:
        """Clean and normalize query text."""
        # Convert to lowercase
        cleaned = text.lower().strip()
        
        # Remove extra whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned)
        
        # Remove special characters but keep important ones
        cleaned = re.sub(r'[^\w\s\-_@]', ' ', cleaned)
        
        # Normalize common test terminology
        normalizations = {
            'log in': 'login',
            'sign in': 'signin',
            'log out': 'logout',
            'sign out': 'signout',
            'check out': 'checkout',
        }
        
        for original, normalized in normalizations.items():
            cleaned = cleaned.replace(original, normalized)
        
        return cleaned.strip()
    
    def _extract_entities(self, text: str) -> Dict[str, List[str]]:
        """Extract entities from query text."""
        entities = {
            'actions': [],
            'objects': [],
            'conditions': [],
            'values': []
        }
        
        # Action verbs common in BDD
        action_patterns = [
            r'\b(click|tap|enter|type|fill|select|choose|navigate|verify|check|validate|confirm)\b',
            r'\b(login|logout|signin|signout|checkout|purchase|add|remove|delete|update|create)\b'
        ]
        
        for pattern in action_patterns:
            matches = re.findall(pattern, text)
            entities['actions'].extend(matches)
        
        # Objects/elements
        object_patterns = [
            r'\b(button|link|field|page|form|menu|dropdown|checkbox|radio|input)\b',
            r'\b(cart|product|item|user|customer|account|profile|order)\b'
        ]
        
        for pattern in object_patterns:
            matches = re.findall(pattern, text)
            entities['objects'].extend(matches)
        
        # Conditions
        condition_patterns = [
            r'\b(valid|invalid|empty|filled|selected|checked|visible|hidden)\b',
            r'\b(successful|failed|error|correct|incorrect)\b'
        ]
        
        for pattern in condition_patterns:
            matches = re.findall(pattern, text)
            entities['conditions'].extend(matches)
        
        # Remove duplicates
        for key in entities:
            entities[key] = list(set(entities[key]))
        
        return entities
    
    def _infer_filters(self, text: str, original_query: SearchQuery) -> Dict[str, Any]:
        """Infer additional filters from query text."""
        inferred = {}
        
        # Infer device type if not specified
        if not original_query.device_type:
            for device_type, indicators in self.DEVICE_INDICATORS.items():
                if any(indicator in text for indicator in indicators):
                    inferred['device_type'] = device_type
                    break
        
        # Infer priority if not specified
        if not original_query.priority:
            for priority, indicators in self.PRIORITY_INDICATORS.items():
                if any(indicator in text for indicator in indicators):
                    inferred['priority'] = priority
                    break
        
        # Infer test types
        inferred_test_types = []
        for test_type, indicators in self.TEST_TYPE_INDICATORS.items():
            if any(indicator in text for indicator in indicators):
                inferred_test_types.append(test_type)
        
        if inferred_test_types and not original_query.test_types:
            inferred['test_types'] = inferred_test_types
        
        # Infer tags from common BDD patterns
        inferred_tags = []
        
        # Check for Gherkin keywords that might indicate tag preferences
        if 'given' in text and 'when' in text and 'then' in text:
            inferred_tags.append('complete_scenario')
        
        if any(word in text for word in ['error', 'fail', 'invalid']):
            inferred_tags.append('negative')
        elif any(word in text for word in ['success', 'valid', 'correct']):
            inferred_tags.append('positive')
        
        if inferred_tags:
            existing_tags = set(original_query.tags)
            new_tags = [tag for tag in inferred_tags if tag not in existing_tags]
            if new_tags:
                inferred['tags'] = original_query.tags + new_tags
        
        return inferred
    
    def _classify_intent(self, text: str) -> str:
        """Classify the intent of the search query."""
        for intent, patterns in self.INTENT_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    return intent
        
        # Default intent based on query structure
        if any(word in text for word in ['what', 'which', 'show', 'find', 'get']):
            return 'find_scenario'
        elif any(word in text for word in ['similar', 'like', 'related']):
            return 'find_similar'
        else:
            return 'find_scenario'  # Default
    
    def _extract_complexity_hint(self, text: str) -> Optional[str]:
        """Extract complexity hints from query."""
        for complexity, indicators in self.COMPLEXITY_INDICATORS.items():
            if any(indicator in text for indicator in indicators):
                return complexity
        return None
    
    def _extract_functional_areas(self, text: str) -> List[str]:
        """Extract functional areas mentioned in query."""
        found_areas = []
        
        for area, keywords in self.FUNCTIONAL_AREAS.items():
            if any(keyword in text for keyword in keywords):
                found_areas.append(area)
        
        return found_areas
    
    def get_search_suggestions(self, partial_query: str) -> List[str]:
        """Generate search suggestions based on partial query."""
        suggestions = []
        partial_lower = partial_query.lower()
        
        # Common BDD search patterns
        common_patterns = [
            "login with valid credentials",
            "invalid password login attempt",
            "mobile cart management",
            "desktop checkout process",
            "product search functionality",
            "user authentication scenarios",
            "negative test cases for",
            "positive test cases for",
            "security tests for",
            "performance tests for",
            "accessibility tests for",
        ]
        
        # Filter patterns that match partial query
        for pattern in common_patterns:
            if partial_lower in pattern or pattern.startswith(partial_lower):
                suggestions.append(pattern)
        
        # Add functional area suggestions
        for area, keywords in self.FUNCTIONAL_AREAS.items():
            if any(partial_lower in keyword for keyword in keywords):
                suggestions.append(f"{area} test scenarios")
                suggestions.append(f"{area} functionality")
        
        return suggestions[:10]  # Limit to top 10
    
    def explain_query_processing(self, processed_query: ProcessedQuery) -> Dict[str, Any]:
        """Provide explanation of how the query was processed."""
        return {
            'original_query': processed_query.original_text,
            'cleaned_query': processed_query.processed_text,
            'detected_intent': processed_query.query_intent,
            'extracted_entities': processed_query.extracted_entities,
            'functional_areas': processed_query.functional_areas,
            'complexity_hint': processed_query.complexity_hint,
            'inferred_filters': processed_query.inferred_filters,
            'processing_notes': [
                f"Detected {len(processed_query.functional_areas)} functional areas",
                f"Found {sum(len(v) for v in processed_query.extracted_entities.values())} entities",
                f"Applied {len(processed_query.inferred_filters)} inferred filters"
            ]
        }