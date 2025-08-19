@echo off
echo 🚀 BDD Vector Search - Git Publishing Helper
echo ================================================
echo.

cd /d "C:\dev\bdd_vector_search"

echo Current directory: %CD%
echo.

echo Checking Git status...
git status
if errorlevel 1 (
    echo.
    echo ⚠️  No Git repository found. Initializing...
    git init
    echo ✅ Git repository initialized
)

echo.
echo 📁 Files ready to commit:
dir /b *.py *.md *.txt *.yml
echo.

echo Ready to publish! Next steps:
echo.
echo 1. git add .
echo 2. git commit -m "🚀 Initial release: BDD Vector Search Application"  
echo 3. git remote add origin YOUR_REPO_URL
echo 4. git push -u origin main
echo.
echo See GIT_PUBLISHING_GUIDE.md for detailed instructions
echo.
pause