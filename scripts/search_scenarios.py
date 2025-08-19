#!/usr/bin/env python3
"""
Generic Scenario Search CLI

This script provides command-line search capabilities for any domain using
the generic vector search system.

Usage:
    python search_scenarios_generic.py "search query" [options]

Environment Variables:
    DEFAULT_COLLECTION: Name of vector collection to search (default: scenarios)
    SEARCH_LIMIT: Default number of results to return (default: 10)
    MIN_SEARCH_SCORE: Minimum similarity score threshold (default: 0.6)
"""

import os
import sys
import argparse
from pathlib import Path
from typing import List, Optional

# Add src to Python path
script_dir = Path(__file__).parent
src_dir = script_dir.parent / "src"
sys.path.insert(0, str(src_dir))

from search.generic_search import GenericVectorSearch
from models.generic_models import SearchQuery, SearchResult
from config import settings


def print_banner():
    """Print application banner."""
    print("=" * 80)
    print("🔍 GENERIC SCENARIO VECTOR SEARCH - QUERY INTERFACE")
    print("=" * 80)
    print(f"Collection: {settings.DEFAULT_COLLECTION}")
    print(f"Embedding Model: {settings.EMBEDDING_MODEL}")
    print(f"Vector DB: {settings.VECTOR_DB_HOST}:{settings.VECTOR_DB_PORT}")
    print("=" * 80)


def format_search_results(results: List[SearchResult], show_steps: bool = False, show_summary: bool = True) -> None:
    """Format and print search results with optional summary."""
    if not results:
        print("No results found.")
        return
    
    # Phase 1: Display relevant scenarios
    print(f"\n📋 RELEVANT SCENARIOS - {len(results)} MATCHES FOUND")
    print("=" * 80)
    
    for result in results:
        scenario = result.scenario
        
        # Header
        print(f"\n🎯 Rank #{result.rank} | Score: {result.score:.3f}")
        print(f"📝 {scenario.title}")
        
        # Feature info
        if scenario.feature_name:
            print(f"🏷️  Feature: {scenario.feature_name}")
        
        # Tags (limited for readability)
        all_tags = scenario.get_all_tags()
        if all_tags:
            displayed_tags = all_tags[:8]  # Show first 8 tags
            remaining = len(all_tags) - 8
            tags_str = ', '.join('@' + tag for tag in displayed_tags)
            if remaining > 0:
                tags_str += f' ... (+{remaining} more)'
            print(f"🏷️  Tags: {tags_str}")
        
        # Metadata
        metadata_parts = []
        if scenario.priority != "medium":
            metadata_parts.append(f"Priority: {scenario.priority}")
        if scenario.complexity != "medium":
            metadata_parts.append(f"Complexity: {scenario.complexity}")
        if scenario.category:
            metadata_parts.append(f"Category: {scenario.category}")
        
        if metadata_parts:
            print(f"📊 {' | '.join(metadata_parts)}")
        
        # File info
        if scenario.file_path:
            print(f"📁 File: {scenario.file_path}:{scenario.line_number}")
        
        # Steps (if requested and available)
        if show_steps and scenario.steps:
            print(f"📋 Steps ({len(scenario.steps)}):")
            for i, step in enumerate(scenario.steps, 1):
                step_text = f"{step.keyword} {step.text}"
                if len(step_text) > 80:
                    step_text = step_text[:77] + "..."
                print(f"   {i:2d}. {step_text}")
        
        print("-" * 80)
    
    # Phase 2: Comprehensive Summary
    if show_summary:
        display_search_summary(results)


def display_search_summary(results: List[SearchResult]) -> None:
    """Display comprehensive search summary with similarity and reranking analysis."""
    print(f"\n\n📊 SEARCH ANALYSIS SUMMARY")
    print("=" * 80)
    
    # Results statistics
    if results:
        scores = [r.score for r in results]
        print(f"📈 RESULTS STATISTICS:")
        print(f"   🎯 Total Matches: {len(results)}")
        print(f"   📊 Score Range: {min(scores):.3f} - {max(scores):.3f}")
        print(f"   📊 Average Score: {sum(scores)/len(scores):.3f}")
        print(f"   📊 Median Score: {sorted(scores)[len(scores)//2]:.3f}")
        
        # Reranking analysis
        reranked_count = sum(1 for r in results if "rerank_score" in r.metadata)
        if reranked_count > 0:
            print(f"\n🔄 RERANKING ANALYSIS:")
            print(f"   ✅ Status: {'ACTIVE' if settings.ENABLE_RERANKING else 'INACTIVE'}")
            print(f"   📊 Results Reranked: {reranked_count}/{len(results)}")
            
            # Weight configuration
            print(f"   ⚖️  RANKING WEIGHTS:")
            print(f"      🎯 Semantic Similarity: {settings.SEMANTIC_SIMILARITY_WEIGHT:.1%}")
            print(f"      🏷️  Tag Matching: {settings.TAG_MATCH_WEIGHT:.1%}")
            print(f"      ⚡ Priority Boost: {settings.PRIORITY_WEIGHT:.1%}")
            print(f"      🧩 Complexity Pref: {settings.COMPLEXITY_WEIGHT:.1%}")
            print(f"      🏗️  Feature Match: {settings.FUNCTIONAL_AREA_WEIGHT:.1%}")
            
            # Calculate reranking impact
            improvements = []
            for r in results:
                if "semantic_score" in r.metadata:
                    original = float(r.metadata["semantic_score"])
                    improvement = r.score - original
                    improvements.append(improvement)
            
            if improvements:
                avg_improvement = sum(improvements) / len(improvements)
                max_improvement = max(improvements)
                min_improvement = min(improvements)
                
                print(f"   📈 RERANKING IMPACT:")
                print(f"      Average Score Change: {avg_improvement:+.3f}")
                print(f"      Maximum Improvement: {max_improvement:+.3f}")
                print(f"      Minimum Change: {min_improvement:+.3f}")
        
        # Detailed score breakdown for top results
        print(f"\n📋 DETAILED SIMILARITY & RERANKING SCORES:")
        print("─" * 80)
        print(f"{'Rank':<4} {'Title':<35} {'Final':<6} {'Semantic':<8} {'Rerank+':<8}")
        print("─" * 80)
        
        for result in results[:min(10, len(results))]:  # Show top 10 max
            title = result.scenario.title[:32] + "..." if len(result.scenario.title) > 35 else result.scenario.title
            
            if "semantic_score" in result.metadata:
                semantic = float(result.metadata["semantic_score"])
                boost = result.score - semantic
                print(f"{result.rank:<4} {title:<35} {result.score:<6.3f} {semantic:<8.3f} {boost:+<8.3f}")
            else:
                print(f"{result.rank:<4} {title:<35} {result.score:<6.3f} {'N/A':<8} {'N/A':<8}")
        
        # System performance info
        print(f"\n⚡ SYSTEM PERFORMANCE:")
        print(f"   🤖 Embedding Model: {settings.EMBEDDING_MODEL}")
        print(f"   🎯 Vector Dimensions: {settings.EMBEDDING_DIMENSION}")
        print(f"   🌐 Database: {settings.VECTOR_DB_HOST}:{settings.VECTOR_DB_PORT}")
        print(f"   📊 Collection: {settings.DEFAULT_COLLECTION}")
        
    print("=" * 80)


def interactive_search(vector_search: GenericVectorSearch) -> None:
    """Interactive search mode."""
    print("\n🔍 Interactive Search Mode")
    print("Type your search queries (or 'quit' to exit)")
    print("Commands: 'help', 'info', 'clear'")
    print("-" * 50)
    
    while True:
        try:
            query_text = input("\n🔎 Query: ").strip()
            
            if not query_text:
                continue
            
            if query_text.lower() in ['quit', 'exit', 'q']:
                print("Goodbye! 👋")
                break
            
            if query_text.lower() == 'help':
                print_help()
                continue
            
            if query_text.lower() == 'info':
                show_collection_info(vector_search)
                continue
            
            if query_text.lower() == 'clear':
                os.system('cls' if os.name == 'nt' else 'clear')
                print_banner()
                continue
            
            # Perform search
            query = SearchQuery(
                text=query_text,
                limit=settings.DEFAULT_SEARCH_LIMIT,
                min_score=settings.MIN_SEARCH_SCORE
            )
            
            print(f"Searching for: '{query_text}'...")
            results = vector_search.search(query)
            format_search_results(results, show_steps=True, show_summary=True)
            
        except KeyboardInterrupt:
            print("\n\nGoodbye! 👋")
            break
        except Exception as e:
            print(f"❌ Search error: {e}")


def print_help():
    """Print help information."""
    print("\n📚 Help:")
    print("  - Enter any natural language query to search scenarios")
    print("  - Use specific terms from your domain for better results")
    print("  - Tag names can be included in queries (e.g., 'login @api')")
    print("  - Feature names can help narrow results")
    print("\n💡 Examples:")
    print("  'user authentication with email'")
    print("  'error handling for invalid input'")  
    print("  'search functionality performance'")
    print("\n🎛️  Commands:")
    print("  help  - Show this help")
    print("  info  - Show collection information")
    print("  clear - Clear screen")
    print("  quit  - Exit interactive mode")


def show_collection_info(vector_search: GenericVectorSearch) -> None:
    """Show collection information."""
    try:
        info = vector_search.get_collection_info()
        print(f"\n📊 Collection Information:")
        print(f"  Name: {info.get('name', 'Unknown')}")
        print(f"  Status: {info.get('status', 'Unknown')}")
        print(f"  Scenarios: {info.get('points_count', 'Unknown')}")
        print(f"  Vectors: {info.get('vectors_count', 'Unknown')}")
        print(f"  Segments: {info.get('segments_count', 'Unknown')}")
    except Exception as e:
        print(f"❌ Error getting collection info: {e}")


def main():
    """Main search function."""
    parser = argparse.ArgumentParser(description="Generic Scenario Search CLI")
    parser.add_argument("query", nargs="?", help="Search query text")
    parser.add_argument("--collection", type=str, help="Override collection name")
    parser.add_argument("--limit", type=int, default=settings.DEFAULT_SEARCH_LIMIT, 
                       help="Maximum number of results")
    parser.add_argument("--min-score", type=float, default=settings.MIN_SEARCH_SCORE,
                       help="Minimum similarity score threshold")
    parser.add_argument("--tags", nargs="*", help="Filter by tags")
    parser.add_argument("--category", type=str, help="Filter by category")
    parser.add_argument("--priority", type=str, choices=["low", "medium", "high", "critical"],
                       help="Filter by priority")
    parser.add_argument("--complexity", type=str, choices=["simple", "medium", "complex"],
                       help="Filter by complexity")
    parser.add_argument("--feature", type=str, help="Filter by feature name")
    parser.add_argument("--show-steps", action="store_true", help="Show scenario steps")
    parser.add_argument("--interactive", "-i", action="store_true", help="Interactive mode")
    parser.add_argument("--info", action="store_true", help="Show collection info and exit")
    
    args = parser.parse_args()
    
    # Print banner
    print_banner()
    
    # Initialize vector search
    collection_name = args.collection or settings.DEFAULT_COLLECTION
    
    try:
        print(f"🔌 Connecting to collection '{collection_name}'...")
        vector_search = GenericVectorSearch(collection_name=collection_name)
        print("✅ Connected successfully")
        
        # Show collection info if requested
        if args.info:
            show_collection_info(vector_search)
            return 0
        
        # Interactive mode
        if args.interactive or not args.query:
            interactive_search(vector_search)
            return 0
        
        # Single query mode
        query = SearchQuery(
            text=args.query,
            limit=args.limit,
            min_score=args.min_score,
            tags=args.tags,
            category=args.category,
            priority=args.priority,
            complexity=args.complexity,
            feature_name=args.feature
        )
        
        print(f"\n🔍 Searching: '{args.query}'")
        if args.tags:
            print(f"🏷️  Tags: {', '.join(args.tags)}")
        if args.category:
            print(f"📂 Category: {args.category}")
        if args.priority:
            print(f"⚡ Priority: {args.priority}")
        if args.complexity:
            print(f"🧩 Complexity: {args.complexity}")
        if args.feature:
            print(f"🏷️  Feature: {args.feature}")
        
        results = vector_search.search(query)
        format_search_results(results, show_steps=args.show_steps, show_summary=True)
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Search cancelled by user")
        return 130
    except Exception as e:
        print(f"\n❌ Search failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())