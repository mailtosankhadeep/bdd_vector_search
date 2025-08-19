import os
import re
from pathlib import Path
from typing import List, Iterator, Optional, Dict, Any
from datetime import datetime

from ..models.generic_models import ScenarioDefinition, StepDefinition
from ..config import settings


class GenericScenarioParser:
    """Generic parser for scenario files (Gherkin .feature files by default, but configurable)."""
    
    def __init__(self, 
                 feature_keyword: str = None,
                 scenario_keyword: str = None,
                 file_extension: str = None):
        """Initialize parser with configurable keywords."""
        self.feature_keyword = feature_keyword or settings.FEATURE_KEYWORD
        self.scenario_keyword = scenario_keyword or settings.SCENARIO_KEYWORD
        self.file_extension = file_extension or settings.FEATURE_FILE_EXTENSION
        
        # Configurable step keywords (can be extended for different domains)
        self.step_keywords = ["Given", "When", "Then", "And", "But", "★", "*"]
        
        # Compiled regex patterns
        self.tag_pattern = re.compile(r'@([a-zA-Z0-9_-]+)')
        self.feature_pattern = re.compile(rf'^{self.feature_keyword}:\s*(.+)$', re.IGNORECASE)
        self.scenario_pattern = re.compile(rf'^{self.scenario_keyword}:\s*(.+)$', re.IGNORECASE)
        self.step_pattern = re.compile(r'^(Given|When|Then|And|But|\*|★)\s+(.+)$')
        
    def parse_files_recursively(self, directory_path: Path) -> Iterator[ScenarioDefinition]:
        """Parse all scenario files in directory and subdirectories."""
        if not directory_path.exists():
            print(f"Directory does not exist: {directory_path}")
            return
        
        for root, dirs, files in os.walk(directory_path):
            for file in files:
                if file.endswith(self.file_extension):
                    file_path = Path(root) / file
                    try:
                        scenarios = self.parse_file(file_path)
                        for scenario in scenarios:
                            yield scenario
                    except Exception as e:
                        print(f"Error parsing {file_path}: {e}")
                        continue
    
    def parse_file(self, file_path: Path) -> List[ScenarioDefinition]:
        """Parse a single scenario file."""
        if not file_path.exists():
            return []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            scenarios = self._parse_content(content, str(file_path))
            return scenarios
            
        except Exception as e:
            print(f"Failed to parse {file_path}: {e}")
            return []
    
    def _parse_content(self, content: str, file_path: str) -> List[ScenarioDefinition]:
        """Parse file content and extract scenarios."""
        lines = content.split('\n')
        scenarios = []
        
        # Current parsing state
        current_feature = None
        current_feature_desc = None
        current_feature_tags = []
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                i += 1
                continue
            
            # Parse tags
            if line.startswith('@'):
                tags = self.tag_pattern.findall(line)
                
                # Look ahead to see if this is for a feature or scenario
                next_non_empty_line = self._get_next_non_empty_line(lines, i)
                if next_non_empty_line and self.feature_pattern.match(next_non_empty_line):
                    current_feature_tags = tags
                else:
                    # These are scenario tags, will be handled when parsing scenario
                    pass
                i += 1
                continue
            
            # Parse feature
            feature_match = self.feature_pattern.match(line)
            if feature_match:
                current_feature = feature_match.group(1).strip()
                current_feature_desc = None
                
                # Look for feature description on next lines
                j = i + 1
                desc_lines = []
                while j < len(lines):
                    desc_line = lines[j].strip()
                    if not desc_line or desc_line.startswith('#'):
                        j += 1
                        continue
                    
                    # Stop if we hit a scenario, background, or another feature element
                    if (desc_line.startswith('@') or 
                        self.scenario_pattern.match(desc_line) or
                        desc_line.lower().startswith('background:') or
                        self.feature_pattern.match(desc_line)):
                        break
                    
                    desc_lines.append(desc_line)
                    j += 1
                
                if desc_lines:
                    current_feature_desc = '\n'.join(desc_lines)
                
                i += 1
                continue
            
            # Parse scenario
            scenario_match = self.scenario_pattern.match(line)
            if scenario_match:
                scenario_title = scenario_match.group(1).strip()
                
                # Get tags from previous line(s)
                scenario_tags = []
                k = i - 1
                while k >= 0:
                    prev_line = lines[k].strip()
                    if prev_line.startswith('@'):
                        scenario_tags.extend(self.tag_pattern.findall(prev_line))
                        k -= 1
                    elif prev_line == '' or prev_line.startswith('#'):
                        k -= 1
                    else:
                        break
                
                # Parse scenario steps
                steps, next_index = self._parse_steps(lines, i + 1)
                
                # Create scenario
                scenario = ScenarioDefinition(
                    title=scenario_title,
                    steps=steps,
                    tags=list(reversed(scenario_tags)),  # Reverse to maintain original order
                    feature_tags=current_feature_tags.copy(),
                    feature_name=current_feature or "",
                    feature_description=current_feature_desc,
                    file_path=file_path,
                    line_number=i + 1,
                    last_modified=datetime.fromtimestamp(os.path.getmtime(file_path)) if os.path.exists(file_path) else None
                )
                
                # Infer metadata from tags and content
                self._infer_metadata(scenario)
                
                scenarios.append(scenario)
                i = next_index
                continue
            
            i += 1
        
        return scenarios
    
    def _get_next_non_empty_line(self, lines: List[str], current_index: int) -> Optional[str]:
        """Get the next non-empty, non-comment line."""
        for i in range(current_index + 1, len(lines)):
            line = lines[i].strip()
            if line and not line.startswith('#'):
                return line
        return None
    
    def _parse_steps(self, lines: List[str], start_index: int) -> tuple[List[StepDefinition], int]:
        """Parse scenario steps starting from given index."""
        steps = []
        i = start_index
        
        while i < len(lines):
            line = lines[i].strip()
            
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                i += 1
                continue
            
            # Stop parsing steps if we hit another scenario, feature, or tags
            if (line.startswith('@') or 
                self.scenario_pattern.match(line) or
                self.feature_pattern.match(line) or
                line.lower().startswith('background:') or
                line.lower().startswith('scenario outline:') or
                line.lower().startswith('examples:')):
                break
            
            # Parse step
            step_match = self.step_pattern.match(line)
            if step_match:
                keyword = step_match.group(1)
                text = step_match.group(2).strip()
                
                # Handle data tables and docstrings (simplified)
                arguments = []
                j = i + 1
                while j < len(lines):
                    next_line = lines[j].strip()
                    
                    # Data table
                    if next_line.startswith('|') and next_line.endswith('|'):
                        arguments.append(next_line)
                        j += 1
                    # Docstring
                    elif next_line.startswith('"""') or next_line.startswith("'''"):
                        # Find closing docstring
                        delimiter = next_line[:3]
                        docstring_lines = [next_line]
                        j += 1
                        while j < len(lines) and not lines[j].strip().endswith(delimiter):
                            docstring_lines.append(lines[j])
                            j += 1
                        if j < len(lines):
                            docstring_lines.append(lines[j])
                            j += 1
                        arguments.append('\n'.join(docstring_lines))
                    else:
                        break
                
                step = StepDefinition(
                    keyword=keyword,
                    text=text,
                    line_number=i + 1,
                    arguments=arguments
                )
                
                steps.append(step)
                i = j
            else:
                # If line doesn't match step pattern, continue
                i += 1
        
        return steps, i
    
    def _infer_metadata(self, scenario: ScenarioDefinition) -> None:
        """Infer metadata from scenario content and tags."""
        all_tags = scenario.get_all_tags()
        
        # Infer priority from tags
        priority_tags = ['critical', 'high', 'medium', 'low']
        for tag in all_tags:
            if tag.lower() in priority_tags:
                scenario.priority = tag.lower()
                break
        
        # Infer complexity from steps count and content
        step_count = len(scenario.steps)
        if step_count <= 3:
            scenario.complexity = 'simple'
        elif step_count <= 7:
            scenario.complexity = 'medium'
        else:
            scenario.complexity = 'complex'
        
        # Override complexity from tags if specified
        complexity_tags = ['simple', 'medium', 'complex']
        for tag in all_tags:
            if tag.lower() in complexity_tags:
                scenario.complexity = tag.lower()
                break
        
        # Infer category from tags or feature name
        # Look for common category indicators
        category_indicators = ['ui', 'api', 'integration', 'unit', 'e2e', 'smoke', 'regression', 
                             'functional', 'performance', 'security', 'accessibility']
        
        for tag in all_tags:
            if tag.lower() in category_indicators:
                scenario.category = tag.lower()
                break
        
        # If no category from tags, try to infer from feature name
        if not scenario.category and scenario.feature_name:
            feature_lower = scenario.feature_name.lower()
            for indicator in category_indicators:
                if indicator in feature_lower:
                    scenario.category = indicator
                    break
        
        # Store original tags in custom attributes for full traceability
        scenario.custom_attributes['original_file_tags'] = scenario.tags.copy()
        scenario.custom_attributes['original_feature_tags'] = scenario.feature_tags.copy()


# Factory function for backward compatibility
def create_parser(feature_keyword: str = None, 
                 scenario_keyword: str = None,
                 file_extension: str = None) -> GenericScenarioParser:
    """Create a configured parser instance."""
    return GenericScenarioParser(
        feature_keyword=feature_keyword,
        scenario_keyword=scenario_keyword,
        file_extension=file_extension
    )


# Default parser instance
default_parser = GenericScenarioParser()