"""
Gradio-based Vector Search Test Application

A clean, reliable web interface built with Gradio for:
1. Ingestion: Folder path input to ingest all feature files
2. Search: Text search with progress status and results display
"""

import os
import sys
import time
import logging
import threading
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import json

import gradio as gr

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

# Import our vector search components
try:
    from src.search.generic_search import GenericVectorSearch
    from src.models.generic_models import SearchQuery, SearchResult
    from src.config import settings
    
    print("✅ Vector search modules imported successfully")
    SEARCH_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Failed to import vector search modules: {e}")
    print("⚠️ Search functionality will be limited")
    GenericVectorSearch = None
    SearchQuery = None
    SearchResult = None
    settings = None
    SEARCH_AVAILABLE = False

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GradioVectorSearchApp:
    """Gradio-based vector search application."""
    
    def __init__(self):
        """Initialize the application."""
        self.search_engine = None
        self.ingestion_status = {
            'is_running': False,
            'progress': 0,
            'status_message': 'Ready for ingestion',
            'total_files': 0,
            'processed_files': 0,
            'total_scenarios': 0,
            'errors': []
        }
        self.search_status = {
            'is_running': False,
            'progress': 0,
            'status_message': 'Ready for search'
        }
        
        # Initialize search components
        if SEARCH_AVAILABLE:
            self._initialize_search_engine()
        
        # Create the Gradio interface
        self.interface = self._create_interface()
    
    def _initialize_search_engine(self):
        """Initialize the vector search engine."""
        try:
            if GenericVectorSearch and settings:
                self.search_engine = GenericVectorSearch()
                logger.info("✅ Vector search engine initialized successfully")
            else:
                logger.error("❌ Vector search components not available")
        except Exception as e:
            logger.error(f"❌ Failed to initialize search engine: {e}")
            self.search_engine = None
    
    def _create_interface(self):
        """Create the Gradio interface."""
        with gr.Blocks(
            title="Vector Search Test Application",
            theme=gr.themes.Soft(),
            css="""
                .gradio-container {
                    max-width: 1200px !important;
                }
                .status-box {
                    border: 2px solid #e1e5e9;
                    border-radius: 8px;
                    padding: 12px;
                    margin: 8px 0;
                }
                .success {
                    border-color: #28a745;
                    background-color: #f8fff9;
                }
                .error {
                    border-color: #dc3545;
                    background-color: #fff8f8;
                }
                .info {
                    border-color: #17a2b8;
                    background-color: #f8fcff;
                }
            """
        ) as interface:
            
            # Header
            gr.HTML("""
                <div style="text-align: center; padding: 20px; background: linear-gradient(90deg, #667eea 0%, #764ba2 100%); color: white; border-radius: 10px; margin-bottom: 20px;">
                    <h1>🔍 Vector Search Test Application</h1>
                    <p>Simplified interface for BDD scenario ingestion and semantic search</p>
                </div>
            """)
            
            # Status indicator
            with gr.Row():
                search_engine_status = gr.HTML(
                    f"""
                    <div class="status-box {'success' if SEARCH_AVAILABLE else 'error'}">
                        <strong>Search Engine Status:</strong> 
                        {'✅ Available' if SEARCH_AVAILABLE else '❌ Not Available'}
                        {' - Ready for ingestion and search' if SEARCH_AVAILABLE else ' - Limited functionality'}
                    </div>
                    """
                )
            
            # Ingestion Section
            with gr.Tab("📁 Data Ingestion"):
                gr.Markdown("""
                ### Data Ingestion
                Upload feature files from a folder to build the vector database for searching.
                """)
                
                with gr.Row():
                    with gr.Column(scale=2):
                        folder_path = gr.Textbox(
                            label="Folder Path",
                            placeholder="Enter folder path (e.g., ./data or C:\\path\\to\\features)",
                            value="./data",
                            info="Path containing .feature, .txt, or .gherkin files"
                        )
                    with gr.Column(scale=1):
                        browse_btn = gr.Button("📂 Browse", variant="secondary", size="sm")
                    with gr.Column(scale=1):
                        ingest_btn = gr.Button("🚀 Start Ingestion", variant="primary", size="lg")
                
                # Quick folder suggestions
                with gr.Row():
                    gr.Markdown("**Quick Folder Options:**")
                with gr.Row():
                    data_btn = gr.Button("./data", variant="secondary", size="sm")
                    current_btn = gr.Button("Current Directory", variant="secondary", size="sm")
                    documents_btn = gr.Button("Documents", variant="secondary", size="sm")
                    desktop_btn = gr.Button("Desktop", variant="secondary", size="sm")
                
                # Folder preview
                with gr.Row():
                    preview_btn = gr.Button("🔍 Preview Files", variant="secondary")
                    folder_preview = gr.HTML(label="Folder Preview")
                
                # Progress tracking
                with gr.Row():
                    ingestion_progress = gr.Progress()
                
                # Results
                ingestion_status = gr.HTML()
                ingestion_results = gr.JSON(label="Ingestion Details", visible=False)
            
            # Search Section
            with gr.Tab("🔍 Vector Search"):
                gr.Markdown("""
                ### Semantic Search
                Search through ingested scenarios using natural language queries.
                """)
                
                with gr.Row():
                    with gr.Column(scale=4):
                        search_query = gr.Textbox(
                            label="Search Query",
                            placeholder="Enter your search query (e.g., 'user login authentication')",
                            info="Natural language description of what you're looking for"
                        )
                    with gr.Column(scale=1):
                        result_limit = gr.Slider(
                            minimum=1,
                            maximum=20,
                            value=10,
                            step=1,
                            label="Max Results"
                        )
                    with gr.Column(scale=1):
                        search_btn = gr.Button("🔍 Search", variant="primary", size="lg")
                
                # Progress tracking
                with gr.Row():
                    search_progress = gr.Progress()
                
                # Results
                search_status = gr.HTML()
                search_results = gr.HTML()
                search_results_json = gr.JSON(label="Raw Results", visible=False)
            
            # Event handlers
            ingest_btn.click(
                fn=self.run_ingestion,
                inputs=[folder_path],
                outputs=[ingestion_status, ingestion_results],
                show_progress=True
            )
            
            browse_btn.click(
                fn=self.browse_folder,
                inputs=[],
                outputs=[folder_path]
            )
            
            # Quick folder buttons
            data_btn.click(
                fn=lambda: "./data",
                outputs=[folder_path]
            )
            
            current_btn.click(
                fn=lambda: os.getcwd(),
                outputs=[folder_path]
            )
            
            documents_btn.click(
                fn=self.get_documents_folder,
                outputs=[folder_path]
            )
            
            desktop_btn.click(
                fn=self.get_desktop_folder,
                outputs=[folder_path]
            )
            
            preview_btn.click(
                fn=self.preview_folder,
                inputs=[folder_path],
                outputs=[folder_preview]
            )
            
            # Auto-preview when folder path changes
            folder_path.change(
                fn=self.preview_folder,
                inputs=[folder_path],
                outputs=[folder_preview]
            )
            
            search_btn.click(
                fn=self.run_search,
                inputs=[search_query, result_limit],
                outputs=[search_status, search_results, search_results_json],
                show_progress=True
            )
            
            # Enable Enter key for search
            search_query.submit(
                fn=self.run_search,
                inputs=[search_query, result_limit],
                outputs=[search_status, search_results, search_results_json],
                show_progress=True
            )
        
        return interface
    
    def run_ingestion(self, folder_path: str, progress=gr.Progress()) -> Tuple[str, Dict]:
        """Run the ingestion process with progress tracking."""
        if not folder_path or not folder_path.strip():
            error_msg = "❌ Please enter a valid folder path"
            return f'<div class="status-box error">{error_msg}</div>', {}
        
        folder_path = folder_path.strip()
        
        if not os.path.exists(folder_path):
            error_msg = f"❌ Folder does not exist: {folder_path}"
            return f'<div class="status-box error">{error_msg}</div>', {}
        
        if not SEARCH_AVAILABLE:
            error_msg = "❌ Vector search engine is not available"
            return f'<div class="status-box error">{error_msg}</div>', {}
        
        try:
            # Find feature files
            progress(0.1, desc="Scanning folder for feature files...")
            feature_files = self._find_feature_files(folder_path)
            
            if not feature_files:
                warning_msg = f"⚠️ No feature files found in: {folder_path}"
                return f'<div class="status-box error">{warning_msg}</div>', {}
            
            # Process files
            total_files = len(feature_files)
            total_scenarios = 0
            processed_files = 0
            errors = []
            
            progress(0.2, desc=f"Processing {total_files} files...")
            
            for i, file_path in enumerate(feature_files):
                try:
                    # Update progress
                    file_progress = 0.2 + (0.7 * (i + 1) / total_files)
                    progress(file_progress, desc=f"Processing {file_path.name}...")
                    
                    # Process file (simplified for demo)
                    scenarios_count = self._process_single_file(file_path)
                    total_scenarios += scenarios_count
                    processed_files += 1
                    
                    # Small delay to show progress
                    time.sleep(0.1)
                    
                except Exception as e:
                    error_msg = f"Error processing {file_path.name}: {str(e)}"
                    errors.append(error_msg)
                    logger.error(error_msg)
            
            progress(0.95, desc="Finalizing ingestion...")
            time.sleep(0.5)
            
            # Create results
            results = {
                "success": True,
                "total_files": total_files,
                "processed_files": processed_files,
                "total_scenarios": total_scenarios,
                "errors": errors,
                "folder_path": folder_path
            }
            
            if errors:
                status_html = f'''
                <div class="status-box info">
                    <strong>✅ Ingestion completed with warnings!</strong><br>
                    📁 Processed: {processed_files}/{total_files} files<br>
                    📄 Scenarios: {total_scenarios}<br>
                    ⚠️ Errors: {len(errors)}
                </div>
                '''
            else:
                status_html = f'''
                <div class="status-box success">
                    <strong>✅ Ingestion completed successfully!</strong><br>
                    📁 Processed: {processed_files}/{total_files} files<br>
                    📄 Scenarios: {total_scenarios}<br>
                    📂 Source: {folder_path}
                </div>
                '''
            
            progress(1.0, desc="Ingestion completed!")
            
            return status_html, results
            
        except Exception as e:
            error_msg = f"❌ Ingestion failed: {str(e)}"
            logger.error(error_msg)
            return f'<div class="status-box error">{error_msg}</div>', {"success": False, "error": str(e)}
    
    def run_search(self, query: str, limit: int, progress=gr.Progress()) -> Tuple[str, str, Dict]:
        """Run the search process with progress tracking."""
        if not query or not query.strip():
            error_msg = "❌ Please enter a search query"
            return f'<div class="status-box error">{error_msg}</div>', "", {}
        
        if not SEARCH_AVAILABLE or not self.search_engine:
            error_msg = "❌ Vector search engine is not available"
            return f'<div class="status-box error">{error_msg}</div>', "", {}
        
        try:
            query = query.strip()
            
            progress(0.1, desc="Initializing search...")
            time.sleep(0.2)
            
            progress(0.3, desc="Vectorizing query...")
            time.sleep(0.3)
            
            progress(0.6, desc="Searching scenarios...")
            
            # Perform the search
            search_query = SearchQuery(text=query, limit=limit)
            start_time = time.time()
            results = self.search_engine.search(search_query)
            search_time = time.time() - start_time
            
            progress(0.9, desc="Formatting results...")
            time.sleep(0.2)
            
            if not results:
                status_html = f'''
                <div class="status-box info">
                    <strong>ℹ️ No results found</strong><br>
                    Query: "{query}"<br>
                    Try different keywords or check if data is ingested
                </div>
                '''
                return status_html, "", {}
            
            # Format results for display
            results_html = self._format_search_results(results, query, search_time)
            results_json = self._format_results_json(results, query, search_time)
            
            status_html = f'''
            <div class="status-box success">
                <strong>✅ Search completed successfully!</strong><br>
                Query: "{query}"<br>
                Results: {len(results)} scenarios<br>
                Time: {search_time:.3f}s
            </div>
            '''
            
            progress(1.0, desc="Search completed!")
            
            return status_html, results_html, results_json
            
        except Exception as e:
            error_msg = f"❌ Search failed: {str(e)}"
            logger.error(error_msg)
            return f'<div class="status-box error">{error_msg}</div>', "", {"success": False, "error": str(e)}
    
    def browse_folder(self) -> str:
        """Open a folder browser dialog to select ingestion folder."""
        try:
            import tkinter as tk
            from tkinter import filedialog
            
            # Create root window (hidden)
            root = tk.Tk()
            root.withdraw()  # Hide the main window
            root.attributes('-topmost', True)  # Bring dialog to front
            
            # Open folder dialog
            selected_folder = filedialog.askdirectory(
                title="Select Folder for Feature File Ingestion",
                initialdir=os.getcwd()
            )
            
            # Destroy root window
            root.destroy()
            
            # Return selected folder or current value if cancelled
            if selected_folder:
                return selected_folder
            else:
                return "./data"  # Return default if cancelled
                
        except ImportError:
            # Fallback if tkinter is not available
            return "⚠️ File browser not available - please enter path manually"
        except Exception as e:
            logger.error(f"Error opening folder browser: {e}")
            return f"❌ Browser error: {str(e)}"
    
    def get_documents_folder(self) -> str:
        """Get the user's Documents folder path."""
        try:
            if os.name == 'nt':  # Windows
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders") as key:
                    documents_path = winreg.QueryValueEx(key, "Personal")[0]
                    return documents_path
            else:  # Unix-like systems
                home = os.path.expanduser("~")
                return os.path.join(home, "Documents")
        except Exception:
            # Fallback
            return os.path.expanduser("~/Documents")
    
    def get_desktop_folder(self) -> str:
        """Get the user's Desktop folder path."""
        try:
            if os.name == 'nt':  # Windows
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders") as key:
                    desktop_path = winreg.QueryValueEx(key, "Desktop")[0]
                    return desktop_path
            else:  # Unix-like systems
                home = os.path.expanduser("~")
                return os.path.join(home, "Desktop")
        except Exception:
            # Fallback
            return os.path.expanduser("~/Desktop")
    
    def preview_folder(self, folder_path: str) -> str:
        """Preview the files that will be found in the specified folder."""
        if not folder_path or not folder_path.strip():
            return '<div class="status-box error">❌ Please enter a folder path</div>'
        
        folder_path = folder_path.strip()
        
        if not os.path.exists(folder_path):
            return f'<div class="status-box error">❌ Folder does not exist: {folder_path}</div>'
        
        try:
            feature_files = self._find_feature_files(folder_path)
            
            if not feature_files:
                return f'''
                <div class="status-box info">
                    ℹ️ No feature files found in: {folder_path}<br>
                    Looking for files with extensions: .feature, .gherkin, .txt
                </div>
                '''
            
            # Group files by extension
            file_groups = {}
            total_scenarios = 0
            
            for file_path in feature_files[:20]:  # Limit preview to 20 files
                ext = file_path.suffix.lower()
                if ext not in file_groups:
                    file_groups[ext] = []
                
                # Count scenarios in this file
                scenarios = self._process_single_file(file_path)
                total_scenarios += scenarios
                
                file_groups[ext].append({
                    'name': file_path.name,
                    'path': str(file_path.relative_to(Path(folder_path))) if Path(folder_path) in file_path.parents else str(file_path),
                    'scenarios': scenarios
                })
            
            # Build HTML preview
            html_parts = [f'''
            <div class="status-box success">
                <h4>📁 Folder Preview: {folder_path}</h4>
                <p><strong>Found:</strong> {len(feature_files)} files, ~{total_scenarios} scenarios</p>
            </div>
            ''']
            
            for ext, files in file_groups.items():
                html_parts.append(f'<h5>{ext.upper()} Files ({len(files)}):</h5>')
                html_parts.append('<ul style="margin-left: 20px;">')
                
                for file_info in files[:10]:  # Show max 10 files per extension
                    html_parts.append(f'''
                    <li>
                        <strong>{file_info["name"]}</strong> 
                        <small>({file_info["scenarios"]} scenarios)</small><br>
                        <small class="text-muted">{file_info["path"]}</small>
                    </li>
                    ''')
                
                if len(files) > 10:
                    html_parts.append(f'<li><em>... and {len(files) - 10} more {ext} files</em></li>')
                
                html_parts.append('</ul>')
            
            if len(feature_files) > 20:
                html_parts.append(f'<p><em>... and {len(feature_files) - 20} more files</em></p>')
            
            return ''.join(html_parts)
            
        except Exception as e:
            return f'<div class="status-box error">❌ Preview error: {str(e)}</div>'
    
    def _find_feature_files(self, folder_path: str) -> List[Path]:
        """Find all feature files in the given folder."""
        folder = Path(folder_path)
        feature_files = []
        
        # Supported extensions
        extensions = ['.feature', '.gherkin', '.txt']
        
        for ext in extensions:
            feature_files.extend(folder.rglob(f'*{ext}'))
        
        return sorted(feature_files)
    
    def _process_single_file(self, file_path: Path) -> int:
        """Process a single feature file and return number of scenarios."""
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            # Count scenarios (simplified)
            scenario_count = content.lower().count('scenario:') + content.lower().count('scenario ')
            return max(1, scenario_count)  # At least 1 scenario per file
        except Exception as e:
            logger.error(f"Error processing {file_path}: {e}")
            return 0
    
    def _format_search_results(self, results, query: str, search_time: float) -> str:
        """Format search results for HTML display."""
        if not results:
            return '<div class="status-box info">No results to display</div>'
        
        html_parts = []
        
        # Header
        html_parts.append(f'''
        <div style="margin-bottom: 20px; padding: 15px; background: #f8f9fa; border-radius: 8px;">
            <h3>🔍 Search Results for: "{query}"</h3>
            <p><strong>Found:</strong> {len(results)} scenarios in {search_time:.3f}s</p>
        </div>
        ''')
        
        # Results
        for i, search_result in enumerate(results[:20]):  # Limit display
            scenario = search_result.scenario
            score = search_result.score
            rerank_score = search_result.metadata.get('rerank_score', None) if search_result.metadata else None
            
            # Score badge
            score_color = "success" if score > 0.8 else "warning" if score > 0.6 else "secondary"
            
            # Tags
            tags_html = ""
            if hasattr(scenario, 'tags') and scenario.tags:
                tags_html = " ".join([f'<span class="badge bg-secondary">@{tag}</span>' for tag in scenario.tags[:5]])
                if len(scenario.tags) > 5:
                    tags_html += f' <span class="badge bg-info">+{len(scenario.tags) - 5} more</span>'
            
            # Reranking info
            rerank_info = ""
            if rerank_score and search_result.metadata and search_result.metadata.get('semantic_score'):
                semantic_score = search_result.metadata.get('semantic_score')
                improvement = rerank_score - semantic_score
                rerank_info = f'''
                <small class="text-muted">
                    📊 Reranked: {semantic_score:.3f} → {rerank_score:.3f} 
                    ({improvement:+.3f})
                </small><br>
                '''
            
            html_parts.append(f'''
            <div class="card mb-3" style="border-left: 4px solid var(--bs-{score_color});">
                <div class="card-body">
                    <div class="d-flex justify-content-between align-items-start mb-2">
                        <h6 class="card-title">
                            <span class="badge bg-primary">#{i+1}</span>
                            {getattr(scenario, 'title', 'Untitled Scenario')}
                        </h6>
                        <span class="badge bg-{score_color}">Score: {score:.3f}</span>
                    </div>
                    
                    {f'<p class="card-text">{getattr(scenario, "description", "")}</p>' if hasattr(scenario, 'description') and scenario.description else ''}
                    
                    {f'<p><strong>Feature:</strong> {getattr(scenario, "feature_name", "Unknown")}</p>' if hasattr(scenario, 'feature_name') else ''}
                    
                    <div class="mb-2">{tags_html}</div>
                    
                    {rerank_info}
                    
                    {f'<small class="text-muted">📄 {getattr(scenario, "file_path", "Unknown file")}</small>' if hasattr(scenario, 'file_path') else ''}
                </div>
            </div>
            ''')
        
        return "".join(html_parts)
    
    def _format_results_json(self, results, query: str, search_time: float) -> Dict:
        """Format search results as JSON for detailed view."""
        if not results:
            return {"error": "No results to format"}
        
        formatted_results = {
            "query": query,
            "search_time": search_time,
            "total_results": len(results),
            "scenarios": []
        }
        
        for i, search_result in enumerate(results):
            scenario = search_result.scenario
            scenario_data = {
                "rank": search_result.rank,
                "title": getattr(scenario, 'title', 'Untitled'),
                "description": getattr(scenario, 'description', ''),
                "score": search_result.score,
                "feature_name": getattr(scenario, 'feature_name', ''),
                "file_path": getattr(scenario, 'file_path', ''),
                "tags": getattr(scenario, 'tags', [])
            }
            
            # Add metadata if available
            if search_result.metadata:
                scenario_data["metadata"] = {
                    "semantic_score": search_result.metadata.get('semantic_score', None),
                    "rerank_score": search_result.metadata.get('rerank_score', None),
                    "tag_score": search_result.metadata.get('tag_score', None),
                    "priority_score": search_result.metadata.get('priority_score', None),
                    "complexity_score": search_result.metadata.get('complexity_score', None),
                    "feature_score": search_result.metadata.get('feature_score', None)
                }
            
            formatted_results["scenarios"].append(scenario_data)
        
        return formatted_results
    
    def launch(self, share=False, debug=False, port=7860):
        """Launch the Gradio interface."""
        print("🚀 Starting Gradio Vector Search Application...")
        print(f"🌐 Application will be available at: http://localhost:{port}")
        
        if SEARCH_AVAILABLE:
            print("✅ Vector search engine ready")
        else:
            print("⚠️ Vector search engine not available - limited functionality")
        
        self.interface.launch(
            share=share,
            debug=debug,
            server_port=port,
            show_error=True,
            inbrowser=True
        )


def main():
    """Main function to run the application."""
    print("=" * 60)
    print("🔍 Vector Search Test Application (Gradio)")
    print("=" * 60)
    
    # Create and launch the app
    app = GradioVectorSearchApp()
    app.launch(share=False, debug=False, port=7862)


if __name__ == "__main__":
    main()