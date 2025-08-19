@echo off
echo 🔗 GitHub Repository Connection Helper
echo ========================================
echo.

echo STEP 1: Create your GitHub repository first at:
echo https://github.com/new
echo.

echo STEP 2: Replace YOUR_USERNAME and YOUR_REPO_NAME in the command below:
echo.

set /p username="Enter your GitHub username: "
set /p reponame="Enter your repository name (e.g., bdd-vector-search): "

echo.
echo 🔗 Connecting to GitHub...
git remote add origin https://github.com/%username%/%reponame%.git

echo.
echo 📤 Setting main branch and pushing...
git branch -M main
git push -u origin main

echo.
echo ✅ Repository should now be available at:
echo https://github.com/%username%/%reponame%
echo.
pause