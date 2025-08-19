import re
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from ..models.scenario import (
    BDDScenario, BDDStep, Priority, TestType
)

logger = logging.getLogger(__name__)


@dataclass
class ParsedFeature:
    """Container for parsed feature file data."""
    name: str
    description: str = ""
    file_path: Optional[Path] = None  # Add file path for device type classification
    background_steps: List[BDDStep] = None
    scenarios: List[BDDScenario] = None
    tags: List[str] = None
    
    def __post_init__(self):
        if self.background_steps is None:
            self.background_steps = []
        if self.scenarios is None:
            self.scenarios = []
        if self.tags is None:
            self.tags = []


class GherkinParser:
    """Parser for Gherkin BDD feature files."""
    
    # Step keywords
    STEP_KEYWORDS = {"Given", "When", "Then", "And", "But", "*"}
    
    # Tag patterns
    TAG_PATTERN = re.compile(r'@[\w-]+')
    
    # Scenario patterns
    SCENARIO_PATTERN = re.compile(r'^\s*(Scenario|Scenario Outline):\s*(.+)', re.IGNORECASE)
    FEATURE_PATTERN = re.compile(r'^\s*Feature:\s*(.+)', re.IGNORECASE)
    BACKGROUND_PATTERN = re.compile(r'^\s*Background:\s*', re.IGNORECASE)
    
    def __init__(self):
        """Initialize the Gherkin parser."""
        self.current_file: Optional[Path] = None
    
    def parse_file(self, file_path: Path) -> ParsedFeature:
        """Parse a single Gherkin feature file.
        
        Args:
            file_path: Path to the .feature file
            
        Returns:
            Parsed feature with scenarios
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file format is invalid
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Feature file not found: {file_path}")
        
        self.current_file = file_path
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            return self._parse_content(content, file_path)
            
        except Exception as e:
            logger.error(f"Failed to parse {file_path}: {e}")
            raise ValueError(f"Invalid feature file format: {e}")
    
    def parse_directory(self, directory_path: Path) -> List[ParsedFeature]:
        """Parse all .feature files in a directory.
        
        Args:
            directory_path: Path to directory containing .feature files
            
        Returns:
            List of parsed features
        """
        if not directory_path.exists() or not directory_path.is_dir():
            raise ValueError(f"Directory not found or not a directory: {directory_path}")
        
        features = []
        feature_files = list(directory_path.glob("*.feature"))
        
        if not feature_files:
            logger.warning(f"No .feature files found in {directory_path}")
            return features
        
        logger.info(f"Found {len(feature_files)} feature files in {directory_path}")
        
        for feature_file in feature_files:
            try:
                feature = self.parse_file(feature_file)
                features.append(feature)
                logger.debug(f"Parsed {feature_file.name}: {len(feature.scenarios)} scenarios")
            except Exception as e:
                logger.error(f"Failed to parse {feature_file}: {e}")
                continue
        
        return features
    
    def parse_directory_recursive(self, root_path: Path) -> List[ParsedFeature]:
        """Recursively parse all .feature files in a directory and its subdirectories.
        
        Args:
            root_path: Root path to search for .feature files
            
        Returns:
            List of parsed features from all subdirectories
        """
        if not root_path.exists() or not root_path.is_dir():
            raise ValueError(f"Directory not found or not a directory: {root_path}")
        
        features = []
        # Use ** to recursively search all subdirectories
        feature_files = list(root_path.rglob("*.feature"))
        
        if not feature_files:
            logger.warning(f"No .feature files found recursively in {root_path}")
            return features
        
        logger.info(f"Found {len(feature_files)} feature files recursively in {root_path}")
        
        # Group files by directory for logging
        files_by_dir = {}
        for feature_file in feature_files:
            dir_name = feature_file.parent
            if dir_name not in files_by_dir:
                files_by_dir[dir_name] = []
            files_by_dir[dir_name].append(feature_file)
        
        # Log directory breakdown
        for directory, files in files_by_dir.items():
            logger.info(f"  {directory.name}: {len(files)} .feature files")
        
        # Parse all files
        for feature_file in feature_files:
            try:
                feature = self.parse_file(feature_file)
                features.append(feature)
                logger.info(f"Parsed {feature_file.relative_to(root_path)}: {len(feature.scenarios)} scenarios, {sum(len(s.given_steps) + len(s.when_steps) + len(s.then_steps) for s in feature.scenarios)} steps")
            except Exception as e:
                logger.error(f"Failed to parse {feature_file.relative_to(root_path)}: {e}")
                continue
        
        return features
    
    def _parse_content(self, content: str, file_path: Path) -> ParsedFeature:
        """Parse Gherkin content string."""
        lines = content.split('\n')
        feature = ParsedFeature(name="", description="")
        
        current_scenario = None
        current_step_list = None
        in_background = False
        current_tags = []
        
        for line_num, line in enumerate(lines, 1):
            line = line.rstrip()
            
            # Skip empty lines and comments
            if not line.strip() or line.strip().startswith('#'):
                continue
            
            # Parse tags
            tags = self.TAG_PATTERN.findall(line)
            if tags:
                current_tags.extend([tag[1:] for tag in tags])  # Remove @ prefix
                continue
            
            # Parse feature
            feature_match = self.FEATURE_PATTERN.match(line)
            if feature_match:
                feature.name = feature_match.group(1).strip()
                feature.tags = current_tags.copy()
                current_tags.clear()
                continue
            
            # Parse background
            if self.BACKGROUND_PATTERN.match(line):
                in_background = True
                current_step_list = feature.background_steps
                continue
            
            # Parse scenario
            scenario_match = self.SCENARIO_PATTERN.match(line)
            if scenario_match:
                # Save previous scenario
                if current_scenario:
                    feature.scenarios.append(current_scenario)
                
                # Create new scenario
                scenario_name = scenario_match.group(2).strip()
                scenario_id = self._generate_scenario_id(scenario_name, file_path)
                
                current_scenario = BDDScenario(
                    id=scenario_id,
                    name=scenario_name,
                    feature_name=feature.name,
                    feature_description=feature.description,  # Pass feature description
                    feature_file=str(file_path),
                    line_number=line_num,
                    tags=current_tags.copy(),  # Scenario-level tags
                    feature_tags=feature.tags.copy(),  # Feature-level tags
                    background_steps=feature.background_steps.copy(),
                )
                
                # Extract metadata from tags and scenario name
                self._extract_scenario_metadata(current_scenario)
                
                current_tags.clear()
                in_background = False
                current_step_list = None
                continue
            
            # Parse steps
            step = self._parse_step(line, line_num)
            if step:
                if in_background:
                    feature.background_steps.append(step)
                elif current_scenario:
                    self._add_step_to_scenario(current_scenario, step)
            elif line.strip() and not line.startswith('|'):  # Not a table row
                # Could be scenario description
                if current_scenario and not current_scenario.description:
                    current_scenario.description = line.strip()
                elif not feature.description:
                    feature.description = line.strip()
        
        # Add the last scenario
        if current_scenario:
            feature.scenarios.append(current_scenario)
        
        # Set the file path for device type classification
        feature.file_path = file_path
        
        logger.info(
            f"Parsed {file_path.name}: {len(feature.scenarios)} scenarios, "
            f"{sum(len(s.given_steps + s.when_steps + s.then_steps) for s in feature.scenarios)} steps"
        )
        
        return feature
    
    def _parse_step(self, line: str, line_num: int) -> Optional[BDDStep]:
        """Parse a single Gherkin step."""
        line = line.strip()
        
        for keyword in self.STEP_KEYWORDS:
            if line.startswith(keyword + " "):
                text = line[len(keyword):].strip()
                return BDDStep(
                    keyword=keyword,
                    text=text,
                    line_number=line_num
                )
        
        return None
    
    def _add_step_to_scenario(self, scenario: BDDScenario, step: BDDStep) -> None:
        """Add a step to the appropriate list in a scenario."""
        if step.keyword in {"Given"}:
            scenario.given_steps.append(step)
        elif step.keyword in {"When"}:
            scenario.when_steps.append(step)
        elif step.keyword in {"Then"}:
            scenario.then_steps.append(step)
        elif step.keyword in {"And", "But", "*"}:
            # Add to the last non-empty step list
            if scenario.then_steps:
                scenario.then_steps.append(step)
            elif scenario.when_steps:
                scenario.when_steps.append(step)
            elif scenario.given_steps:
                scenario.given_steps.append(step)
            else:
                # Default to Given if no previous steps
                scenario.given_steps.append(step)
    
    def _generate_scenario_id(self, scenario_name: str, file_path: Path) -> str:
        """Generate a unique ID for a scenario."""
        file_stem = file_path.stem.upper()
        
        # Clean scenario name
        name_clean = re.sub(r'[^a-zA-Z0-9]', '_', scenario_name.upper())
        name_clean = re.sub(r'_+', '_', name_clean).strip('_')
        
        # Limit length
        if len(name_clean) > 30:
            name_clean = name_clean[:30]
        
        return f"{file_stem}_{name_clean}"
    
    def _extract_scenario_metadata(self, scenario: BDDScenario) -> None:
        """Extract priority and test types from scenario tags, feature tags, and name."""
        scenario_lower = scenario.name.lower()
        
        # Combine all tags for analysis
        all_tags = scenario.tags + scenario.feature_tags
        
        # Extract priority from all tags (scenario and feature)
        priority_tags = {'high', 'medium', 'low', 'critical'}
        found_priorities = [tag for tag in all_tags if tag.lower() in priority_tags]
        if found_priorities:
            priority_value = found_priorities[0].lower()
            # Map 'critical' to 'high'
            if priority_value == 'critical':
                priority_value = 'high'
            scenario.priority = Priority(priority_value)
        elif 'critical' in scenario_lower or 'high' in scenario_lower:
            scenario.priority = Priority.HIGH
        elif 'low' in scenario_lower:
            scenario.priority = Priority.LOW
        else:
            scenario.priority = Priority.MEDIUM
        
        # Extract test types from all tags and scenario name/description
        test_type_mapping = {
            'smoke': TestType.SMOKE,
            'positive': TestType.POSITIVE,
            'negative': TestType.NEGATIVE,
            'security': TestType.SECURITY,
            'performance': TestType.PERFORMANCE,
            'accessibility': TestType.ACCESSIBILITY,
            'regression': TestType.REGRESSION,
        }
        
        scenario.test_types = []
        
        # Check all tags (feature + scenario)
        for tag in all_tags:
            tag_lower = tag.lower()
            if tag_lower in test_type_mapping:
                test_type = test_type_mapping[tag_lower]
                if test_type not in scenario.test_types:
                    scenario.test_types.append(test_type)
        
        # Check scenario name and description
        text_to_check = f"{scenario.name} {scenario.description or ''}".lower()
        
        if any(word in text_to_check for word in ['invalid', 'error', 'fail', 'wrong', 'negative']):
            if TestType.NEGATIVE not in scenario.test_types:
                scenario.test_types.append(TestType.NEGATIVE)
        elif any(word in text_to_check for word in ['valid', 'success', 'correct', 'positive']):
            if TestType.POSITIVE not in scenario.test_types:
                scenario.test_types.append(TestType.POSITIVE)
        
        if any(word in text_to_check for word in ['security', 'unauthorized', 'auth', 'login']):
            if TestType.SECURITY not in scenario.test_types:
                scenario.test_types.append(TestType.SECURITY)
        
        if any(word in text_to_check for word in ['performance', 'load', 'speed', 'time']):
            if TestType.PERFORMANCE not in scenario.test_types:
                scenario.test_types.append(TestType.PERFORMANCE)
        
        if 'smoke' in text_to_check:
            if TestType.SMOKE not in scenario.test_types:
                scenario.test_types.append(TestType.SMOKE)
        
        # Default to functional positive if no specific type found
        if not scenario.test_types:
            scenario.test_types.append(TestType.POSITIVE)
    
    def get_statistics(self, features: List[ParsedFeature]) -> Dict[str, Any]:
        """Get parsing statistics for a list of features."""
        total_scenarios = sum(len(f.scenarios) for f in features)
        total_steps = sum(
            len(s.given_steps + s.when_steps + s.then_steps) 
            for f in features 
            for s in f.scenarios
        )
        
        # Priority distribution
        priority_counts = {}
        for feature in features:
            for scenario in feature.scenarios:
                priority = scenario.priority.value
                priority_counts[priority] = priority_counts.get(priority, 0) + 1
        
        # Test type distribution
        test_type_counts = {}
        for feature in features:
            for scenario in feature.scenarios:
                for test_type in scenario.test_types:
                    test_type_counts[test_type.value] = test_type_counts.get(test_type.value, 0) + 1
        
        return {
            "total_features": len(features),
            "total_scenarios": total_scenarios,
            "total_steps": total_steps,
            "avg_scenarios_per_feature": total_scenarios / len(features) if features else 0,
            "avg_steps_per_scenario": total_steps / total_scenarios if total_scenarios else 0,
            "priority_distribution": priority_counts,
            "test_type_distribution": test_type_counts,
        }