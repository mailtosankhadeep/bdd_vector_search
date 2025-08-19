#!/usr/bin/env python3
"""
Generic Scenario Ingestion Script

This script can ingest scenarios from any domain by using configurable settings.
It's completely parameterized and removes all application-specific assumptions.

Usage:
    python ingest_scenarios_fully_generic.py [options]

Environment Variables:
    INGESTION_PATH: Path to directory containing scenario files (default: ./data)
    DEFAULT_COLLECTION: Name of vector collection (default: scenarios) 
    FEATURE_FILE_EXTENSION: File extension for scenario files (default: .feature)
    SCENARIO_KEYWORD: Keyword for scenarios (default: Scenario)
    FEATURE_KEYWORD: Keyword for features (default: Feature)
    CLEAR_COLLECTION: Whether to clear collection before ingestion (default: True)
    BATCH_SIZE: Batch size for processing (default: 16)
"""

import os
import sys
import argparse
from pathlib import Path
from typing import List, Optional
from datetime import datetime

# Add src to Python path
script_dir = Path(__file__).parent
src_dir = script_dir.parent / "src"
sys.path.insert(0, str(src_dir))

from parsers.generic_parser import GenericScenarioParser
from search.generic_search import GenericVectorSearch
from models.generic_models import ScenarioDefinition
from config import settings


def print_banner():
    """Print application banner."""
    print("=" * 80)
    print("🔍 GENERIC SCENARIO VECTOR SEARCH - INGESTION")
    print("=" * 80)
    print(f"Domain: {settings.SCENARIO_KEYWORD}-based files")
    print(f"File Extension: {settings.FEATURE_FILE_EXTENSION}")
    print(f"Ingestion Path: {settings.INGESTION_PATH}")
    print(f"Collection: {settings.DEFAULT_COLLECTION}")
    print(f"Embedding Model: {settings.EMBEDDING_MODEL}")
    print("=" * 80)


def validate_environment() -> List[str]:
    """Validate the environment and return any issues."""
    issues = []
    
    # Check ingestion path
    if not settings.INGESTION_PATH.exists():
        issues.append(f"Ingestion path does not exist: {settings.INGESTION_PATH}")
    
    # Check for scenario files
    files_found = list(settings.INGESTION_PATH.rglob(f"*{settings.FEATURE_FILE_EXTENSION}"))
    if not files_found:
        issues.append(f"No {settings.FEATURE_FILE_EXTENSION} files found in {settings.INGESTION_PATH}")
    
    # Validate settings
    validation_issues = []
    try:
        from config import validate_settings
        validation_issues = validate_settings()
        if validation_issues:
            issues.extend([f"Config: {k} - {v}" for k, v in validation_issues.items()])
    except Exception as e:
        issues.append(f"Config validation error: {e}")
    
    return issues


def parse_scenarios(ingestion_path: Path, 
                   feature_keyword: str = None,
                   scenario_keyword: str = None,
                   file_extension: str = None) -> List[ScenarioDefinition]:
    """Parse all scenarios from the ingestion directory."""
    print(f"\n📂 Parsing {scenario_keyword or settings.SCENARIO_KEYWORD} files...")
    
    # Create parser with configurable keywords
    parser = GenericScenarioParser(
        feature_keyword=feature_keyword,
        scenario_keyword=scenario_keyword,
        file_extension=file_extension
    )
    
    scenarios = []
    file_count = 0
    
    # Parse all files recursively
    for scenario in parser.parse_files_recursively(ingestion_path):
        scenarios.append(scenario)
        
        # Print progress every 50 scenarios
        if len(scenarios) % 50 == 0:
            print(f"  Parsed {len(scenarios)} scenarios so far...")
    
    # Count files processed
    files_found = list(ingestion_path.rglob(f"*{file_extension or settings.FEATURE_FILE_EXTENSION}"))
    file_count = len(files_found)
    
    print(f"✅ Successfully parsed {len(scenarios)} scenarios from {file_count} files")
    
    return scenarios


def analyze_scenarios(scenarios: List[ScenarioDefinition]) -> None:
    """Analyze and print statistics about parsed scenarios."""
    if not scenarios:
        print("⚠️  No scenarios to analyze")
        return
    
    print(f"\n📊 SCENARIO ANALYSIS")
    print(f"{'='*50}")
    
    # Basic stats
    print(f"Total Scenarios: {len(scenarios)}")
    print(f"Total Steps: {sum(len(s.steps) for s in scenarios)}")
    print(f"Average Steps per Scenario: {sum(len(s.steps) for s in scenarios) / len(scenarios):.1f}")
    
    # Features
    features = set(s.feature_name for s in scenarios if s.feature_name)
    print(f"Unique Features: {len(features)}")
    
    # Tags analysis
    all_tags = []
    for scenario in scenarios:
        all_tags.extend(scenario.get_all_tags())
    
    unique_tags = set(all_tags)
    print(f"Unique Tags: {len(unique_tags)}")
    
    if unique_tags:
        # Most common tags
        from collections import Counter
        tag_counts = Counter(all_tags)
        top_tags = tag_counts.most_common(10)
        
        print(f"\nTop 10 Tags:")
        for tag, count in top_tags:
            print(f"  @{tag}: {count}")
    
    # Priority distribution
    priorities = [s.priority for s in scenarios]
    priority_counts = {}
    for priority in priorities:
        priority_counts[priority] = priority_counts.get(priority, 0) + 1
    
    print(f"\nPriority Distribution:")
    for priority, count in sorted(priority_counts.items()):
        print(f"  {priority}: {count}")
    
    # Complexity distribution
    complexities = [s.complexity for s in scenarios]
    complexity_counts = {}
    for complexity in complexities:
        complexity_counts[complexity] = complexity_counts.get(complexity, 0) + 1
    
    print(f"\nComplexity Distribution:")
    for complexity, count in sorted(complexity_counts.items()):
        print(f"  {complexity}: {count}")
    
    # Sample scenarios
    print(f"\nSample Scenarios:")
    for i, scenario in enumerate(scenarios[:3]):
        print(f"\n{i+1}. {scenario.title}")
        print(f"   Feature: {scenario.feature_name}")
        print(f"   Tags: {', '.join('@' + tag for tag in scenario.get_all_tags())}")
        print(f"   Steps: {len(scenario.steps)}")


def ingest_scenarios(scenarios: List[ScenarioDefinition], 
                    collection_name: str = None,
                    clear_collection: bool = True) -> None:
    """Ingest scenarios into the vector database."""
    if not scenarios:
        print("⚠️  No scenarios to ingest")
        return
    
    collection = collection_name or settings.DEFAULT_COLLECTION
    print(f"\n🚀 Starting ingestion to collection '{collection}'...")
    
    try:
        # Initialize vector search
        vector_search = GenericVectorSearch(collection_name=collection)
        
        # Clear collection if requested
        if clear_collection:
            print(f"🗑️  Clearing existing data from collection '{collection}'...")
            vector_search.clear_collection()
        
        # Ingest scenarios in batches
        batch_size = settings.BATCH_SIZE
        total_batches = (len(scenarios) + batch_size - 1) // batch_size
        
        print(f"📤 Ingesting {len(scenarios)} scenarios in {total_batches} batches...")
        
        for i in range(0, len(scenarios), batch_size):
            batch = scenarios[i:i + batch_size]
            batch_num = (i // batch_size) + 1
            
            print(f"  Processing batch {batch_num}/{total_batches} ({len(batch)} scenarios)...")
            
            try:
                vector_search.index_scenarios(batch)
                print(f"  ✅ Batch {batch_num} completed successfully")
            except Exception as e:
                print(f"  ❌ Error in batch {batch_num}: {e}")
                continue
        
        # Get final collection info
        info = vector_search.get_collection_info()
        print(f"\n🎉 Ingestion completed!")
        print(f"Collection '{collection}' now contains {info.get('points_count', 'unknown')} scenarios")
        
    except Exception as e:
        print(f"❌ Ingestion failed: {e}")
        raise


def test_search(collection_name: str = None, test_queries: List[str] = None) -> None:
    """Test search functionality with sample queries."""
    collection = collection_name or settings.DEFAULT_COLLECTION
    
    if not test_queries:
        test_queries = [
            "user login authentication",
            "data validation error handling",
            "search functionality testing",
        ]
    
    print(f"\n🔍 Testing search functionality...")
    
    try:
        vector_search = GenericVectorSearch(collection_name=collection)
        
        for i, query_text in enumerate(test_queries, 1):
            print(f"\nTest Query {i}: '{query_text}'")
            
            from models.generic_models import SearchQuery
            query = SearchQuery(text=query_text, limit=3)
            
            results = vector_search.search(query)
            
            if results:
                print(f"  Found {len(results)} results:")
                for j, result in enumerate(results, 1):
                    print(f"    {j}. {result.scenario.title} (score: {result.score:.3f})")
                    print(f"       Feature: {result.scenario.feature_name}")
                    if result.scenario.get_all_tags():
                        print(f"       Tags: {', '.join('@' + tag for tag in result.scenario.get_all_tags())}")
            else:
                print("  No results found")
    
    except Exception as e:
        print(f"❌ Search test failed: {e}")


def main():
    """Main ingestion function."""
    parser = argparse.ArgumentParser(description="Generic Scenario Ingestion")
    parser.add_argument("--path", type=str, help="Override ingestion path")
    parser.add_argument("--collection", type=str, help="Override collection name")
    parser.add_argument("--no-clear", action="store_true", help="Don't clear collection before ingestion")
    parser.add_argument("--no-test", action="store_true", help="Skip search testing")
    parser.add_argument("--feature-keyword", type=str, help="Override feature keyword")
    parser.add_argument("--scenario-keyword", type=str, help="Override scenario keyword")
    parser.add_argument("--file-extension", type=str, help="Override file extension")
    parser.add_argument("--test-queries", nargs="*", help="Custom test queries")
    
    args = parser.parse_args()
    
    # Print banner
    print_banner()
    
    # Override settings from arguments
    ingestion_path = Path(args.path) if args.path else settings.INGESTION_PATH
    collection_name = args.collection or settings.DEFAULT_COLLECTION
    clear_collection = not args.no_clear
    feature_keyword = args.feature_keyword
    scenario_keyword = args.scenario_keyword
    file_extension = args.file_extension
    
    try:
        # Validate environment
        print("\n🔧 Validating environment...")
        issues = validate_environment()
        if issues:
            print("❌ Environment validation failed:")
            for issue in issues:
                print(f"  - {issue}")
            return 1
        
        print("✅ Environment validation passed")
        
        # Parse scenarios
        scenarios = parse_scenarios(
            ingestion_path,
            feature_keyword=feature_keyword,
            scenario_keyword=scenario_keyword,
            file_extension=file_extension
        )
        
        if not scenarios:
            print("❌ No scenarios found to ingest")
            return 1
        
        # Analyze scenarios
        analyze_scenarios(scenarios)
        
        # Confirm ingestion
        print(f"\n❓ Ready to ingest {len(scenarios)} scenarios into collection '{collection_name}'?")
        if clear_collection:
            print("⚠️  This will CLEAR the existing collection first!")
        
        response = input("Continue? (y/N): ").strip().lower()
        if response != 'y':
            print("Ingestion cancelled")
            return 0
        
        # Perform ingestion
        start_time = datetime.now()
        ingest_scenarios(scenarios, collection_name, clear_collection)
        end_time = datetime.now()
        
        duration = (end_time - start_time).total_seconds()
        print(f"⏱️  Ingestion completed in {duration:.1f} seconds")
        
        # Test search functionality
        if not args.no_test:
            test_search(collection_name, args.test_queries)
        
        print(f"\n🎉 All done! Collection '{collection_name}' is ready for use.")
        return 0
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Ingestion cancelled by user")
        return 130
    except Exception as e:
        print(f"\n❌ Ingestion failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())