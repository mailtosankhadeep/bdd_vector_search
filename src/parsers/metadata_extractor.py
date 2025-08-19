import re
from typing import List, Dict, Any, Optional, Set
from pathlib import Path

from ..models.scenario import BDDScenario, Priority, TestType


class MetadataExtractor:
    """Extract and enhance metadata from BDD scenarios."""
    
    # Functional area keywords mapping
    FUNCTIONAL_AREAS = {
        'login': ['login', 'signin', 'authenticate', 'credential'],
        'logout': ['logout', 'signout', 'logoff'],
        'products': ['product', 'item', 'catalog', 'inventory'],
        'cart': ['cart', 'basket', 'add to cart', 'remove from cart'],
        'checkout': ['checkout', 'purchase', 'payment', 'billing'],
        'navigation': ['navigate', 'menu', 'link', 'page'],
        'search': ['search', 'filter', 'find', 'query'],
        'user_account': ['profile', 'account', 'user settings'],
        'performance': ['load', 'speed', 'response', 'performance'],
        'security': ['security', 'unauthorized', 'permission', 'access control'],
        'mobile': ['swipe', 'tap', 'touch', 'mobile', 'gesture'],
        'accessibility': ['keyboard', 'screen reader', 'accessibility', 'aria'],
    }
    
    # Test complexity indicators
    COMPLEXITY_INDICATORS = {
        'high': ['multiple', 'complex', 'integrated', 'end-to-end', 'workflow'],
        'medium': ['validation', 'verification', 'interaction'],
        'low': ['simple', 'basic', 'single', 'individual'],
    }
    
    # Browser/interaction type indicators  
    INTERACTION_TYPES = {
        'click': ['click', 'button', 'link'],
        'input': ['enter', 'type', 'input', 'fill'],
        'navigation': ['navigate', 'go to', 'visit'],
        'validation': ['verify', 'check', 'validate', 'confirm'],
        'mobile_gesture': ['swipe', 'tap', 'pinch', 'scroll'],
    }
    
    def __init__(self):
        """Initialize the metadata extractor."""
        pass
    
    def extract_functional_areas(self, scenario: BDDScenario) -> List[str]:
        """Extract functional areas from scenario content.
        
        Args:
            scenario: BDD scenario to analyze
            
        Returns:
            List of functional area tags
        """
        # Combine all text for analysis
        scenario_text = self._get_scenario_text(scenario).lower()
        
        functional_areas = []
        
        for area, keywords in self.FUNCTIONAL_AREAS.items():
            if any(keyword in scenario_text for keyword in keywords):
                functional_areas.append(area)
        
        return functional_areas
    
    def extract_complexity_level(self, scenario: BDDScenario) -> str:
        """Determine scenario complexity level.
        
        Args:
            scenario: BDD scenario to analyze
            
        Returns:
            Complexity level: 'high', 'medium', or 'low'
        """
        scenario_text = self._get_scenario_text(scenario).lower()
        step_count = len(scenario.given_steps + scenario.when_steps + scenario.then_steps)
        
        # Check for complexity indicators
        for level, indicators in self.COMPLEXITY_INDICATORS.items():
            if any(indicator in scenario_text for indicator in indicators):
                return level
        
        # Use step count as fallback
        if step_count >= 8:
            return 'high'
        elif step_count >= 4:
            return 'medium'
        else:
            return 'low'
    
    def extract_interaction_types(self, scenario: BDDScenario) -> List[str]:
        """Extract interaction types from scenario steps.
        
        Args:
            scenario: BDD scenario to analyze
            
        Returns:
            List of interaction type tags
        """
        scenario_text = self._get_scenario_text(scenario).lower()
        
        interaction_types = []
        
        for interaction_type, keywords in self.INTERACTION_TYPES.items():
            if any(keyword in scenario_text for keyword in keywords):
                interaction_types.append(interaction_type)
        
        return interaction_types
    
    def extract_test_data_requirements(self, scenario: BDDScenario) -> Dict[str, Any]:
        """Extract test data requirements from scenario.
        
        Args:
            scenario: BDD scenario to analyze
            
        Returns:
            Dictionary with test data requirements
        """
        scenario_text = self._get_scenario_text(scenario)
        
        requirements = {
            'requires_user_account': False,
            'requires_products': False,
            'requires_payment_info': False,
            'requires_test_data': bool(scenario.examples),
            'data_variations': len(scenario.examples),
        }
        
        # Check for specific data requirements
        if any(keyword in scenario_text.lower() for keyword in ['login', 'user', 'account']):
            requirements['requires_user_account'] = True
        
        if any(keyword in scenario_text.lower() for keyword in ['product', 'item', 'cart']):
            requirements['requires_products'] = True
        
        if any(keyword in scenario_text.lower() for keyword in ['payment', 'checkout', 'billing']):
            requirements['requires_payment_info'] = True
        
        return requirements
    
    def extract_browser_requirements(self, scenario: BDDScenario) -> Dict[str, Any]:
        """Extract browser/platform requirements.
        
        Args:
            scenario: BDD scenario to analyze
            
        Returns:
            Dictionary with browser requirements
        """
        scenario_text = self._get_scenario_text(scenario).lower()
        
        requirements = {
            'requires_javascript': False,
            'requires_cookies': False,
            'requires_local_storage': False,
            'cross_browser_compatible': True,
        }
        
        # Detect JavaScript requirements
        js_indicators = ['popup', 'alert', 'modal', 'dynamic', 'ajax']
        if any(indicator in scenario_text for indicator in js_indicators):
            requirements['requires_javascript'] = True
        
        # Detect cookie requirements
        if 'cookie' in scenario_text or 'remember' in scenario_text:
            requirements['requires_cookies'] = True
        
        # Detect storage requirements
        storage_indicators = ['save', 'remember', 'persist', 'store']
        if any(indicator in scenario_text for indicator in storage_indicators):
            requirements['requires_local_storage'] = True
        
        return requirements
    
    def extract_performance_criteria(self, scenario: BDDScenario) -> Dict[str, Any]:
        """Extract performance criteria from scenario.
        
        Args:
            scenario: BDD scenario to analyze
            
        Returns:
            Dictionary with performance criteria
        """
        scenario_text = self._get_scenario_text(scenario).lower()
        
        criteria = {
            'load_time_sensitive': False,
            'expected_response_time': None,
            'concurrent_users': None,
            'performance_critical': TestType.PERFORMANCE in scenario.test_types,
        }
        
        # Look for time-related criteria
        time_patterns = [
            r'(\d+)\s*(second|sec|ms|millisecond)',
            r'within\s+(\d+)',
            r'less\s+than\s+(\d+)',
        ]
        
        for pattern in time_patterns:
            match = re.search(pattern, scenario_text)
            if match:
                criteria['load_time_sensitive'] = True
                criteria['expected_response_time'] = match.group(1)
                break
        
        # Look for concurrency indicators
        concurrency_keywords = ['multiple users', 'concurrent', 'simultaneous']
        if any(keyword in scenario_text for keyword in concurrency_keywords):
            criteria['concurrent_users'] = 'multiple'
        
        return criteria
    
    def enrich_scenario_metadata(self, scenario: BDDScenario) -> BDDScenario:
        """Enrich scenario with extracted metadata.
        
        Args:
            scenario: BDD scenario to enrich
            
        Returns:
            Enriched scenario with additional metadata
        """
        # Extract functional areas and add to tags
        functional_areas = self.extract_functional_areas(scenario)
        scenario.tags.extend([f"area:{area}" for area in functional_areas])
        
        # Add complexity tag
        complexity = self.extract_complexity_level(scenario)
        scenario.tags.append(f"complexity:{complexity}")
        
        # Add interaction type tags
        interactions = self.extract_interaction_types(scenario)
        scenario.tags.extend([f"interaction:{interaction}" for interaction in interactions])
        
        # Remove duplicate tags
        scenario.tags = list(dict.fromkeys(scenario.tags))
        
        return scenario
    
    def get_scenario_metadata_summary(self, scenario: BDDScenario) -> Dict[str, Any]:
        """Get comprehensive metadata summary for a scenario.
        
        Args:
            scenario: BDD scenario to analyze
            
        Returns:
            Complete metadata summary
        """
        return {
            'basic_info': {
                'id': scenario.id,
                'name': scenario.name,
                'feature': scenario.feature_name,
                'device_type': scenario.device_type.value,
                'priority': scenario.priority.value,
                'test_types': [tt.value for tt in scenario.test_types],
            },
            'functional_areas': self.extract_functional_areas(scenario),
            'complexity': self.extract_complexity_level(scenario),
            'interaction_types': self.extract_interaction_types(scenario),
            'test_data': self.extract_test_data_requirements(scenario),
            'browser_requirements': self.extract_browser_requirements(scenario),
            'performance_criteria': self.extract_performance_criteria(scenario),
            'step_counts': {
                'given': len(scenario.given_steps),
                'when': len(scenario.when_steps),
                'then': len(scenario.then_steps),
                'total': len(scenario.given_steps + scenario.when_steps + scenario.then_steps),
            },
            'tags': scenario.tags,
        }
    
    def _get_scenario_text(self, scenario: BDDScenario) -> str:
        """Get combined text from all scenario elements."""
        text_parts = [
            scenario.name,
            scenario.description or "",
            scenario.feature_name,
        ]
        
        # Add step text
        all_steps = scenario.given_steps + scenario.when_steps + scenario.then_steps
        text_parts.extend([f"{step.keyword} {step.text}" for step in all_steps])
        
        # Add background steps
        text_parts.extend([f"{step.keyword} {step.text}" for step in scenario.background_steps])
        
        return " ".join(text_parts)
    
    def analyze_scenario_collection(self, scenarios: List[BDDScenario]) -> Dict[str, Any]:
        """Analyze a collection of scenarios for patterns and insights.
        
        Args:
            scenarios: List of scenarios to analyze
            
        Returns:
            Analysis results with patterns and statistics
        """
        if not scenarios:
            return {}
        
        # Collect metadata from all scenarios
        all_functional_areas = []
        all_complexities = []
        all_interactions = []
        test_data_scenarios = 0
        
        for scenario in scenarios:
            all_functional_areas.extend(self.extract_functional_areas(scenario))
            all_complexities.append(self.extract_complexity_level(scenario))
            all_interactions.extend(self.extract_interaction_types(scenario))
            
            if self.extract_test_data_requirements(scenario)['requires_test_data']:
                test_data_scenarios += 1
        
        # Calculate distributions
        functional_area_dist = self._get_distribution(all_functional_areas)
        complexity_dist = self._get_distribution(all_complexities)
        interaction_dist = self._get_distribution(all_interactions)
        
        return {
            'total_scenarios': len(scenarios),
            'functional_area_coverage': functional_area_dist,
            'complexity_distribution': complexity_dist,
            'interaction_patterns': interaction_dist,
            'test_data_usage': {
                'scenarios_with_data': test_data_scenarios,
                'percentage': (test_data_scenarios / len(scenarios)) * 100,
            },
            'most_common_areas': self._get_top_items(functional_area_dist, 5),
            'most_common_interactions': self._get_top_items(interaction_dist, 5),
        }
    
    def _get_distribution(self, items: List[str]) -> Dict[str, int]:
        """Get frequency distribution of items."""
        distribution = {}
        for item in items:
            distribution[item] = distribution.get(item, 0) + 1
        return distribution
    
    def _get_top_items(self, distribution: Dict[str, int], limit: int) -> List[tuple]:
        """Get top N items from distribution."""
        return sorted(distribution.items(), key=lambda x: x[1], reverse=True)[:limit]