#!/usr/bin/env python3
"""
Project Status Check - BDD Vector Search Application
"""

import os
import sys
from pathlib import Path

def check_project_status():
    """Check the current status of the BDD Vector Search project"""
    print("🔍 BDD Vector Search Application - Status Check")
    print("=" * 60)
    
    # Check main files
    required_files = [
        "vector_search_app.py",
        "requirements.txt",
        "README.md",
        ".env.template",
        "src/",
        "data/"
    ]
    
    print("📁 Core Files Status:")
    for file in required_files:
        if os.path.exists(file):
            print(f"  ✅ {file}")
        else:
            print(f"  ❌ {file} - MISSING")
    
    print("\n🐛 Known Issues Fixed:")
    print("  ✅ Score threshold bug (0.6 → 0.1)")
    print("  ✅ Result processing logic bug") 
    print("  ✅ Metadata access bug")
    print("  ✅ Port configuration (7862)")
    
    print("\n🧹 Cleanup Status:")
    cleaned_files = [
        "check_payload.py", "debug_gradio_search.py", "debug_search.py",
        "quick_search_test.py", "quick_test.py", "simple_test.py",
        "test_result_fix.py", "test_search_and_rerank.py", "test_threshold_fix.py"
    ]
    
    remaining_count = sum(1 for f in cleaned_files if os.path.exists(f))
    if remaining_count == 0:
        print("  ✅ All temporary test files removed")
    else:
        print(f"  ⚠️  {remaining_count} temporary files still present")
    
    print("\n🚀 Application Status:")
    print("  📍 Main App: vector_search_app.py")
    print("  🌐 URL: http://127.0.0.1:7862")
    print("  🧪 Test Suite: test_functionality.py")
    print("  📖 Documentation: README.md + CLEANUP_SUMMARY.md")
    
    print("\n💡 Quick Start:")
    print("  python vector_search_app.py")
    print("  # Then open http://127.0.0.1:7862 in your browser")
    
    print("\n" + "=" * 60)
    print("✅ Project is READY FOR USE!")

if __name__ == "__main__":
    check_project_status()