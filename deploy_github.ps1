# GitHub Initialization Script for HRMS
Write-Host "Preparing Code for GitHub..." -ForegroundColor Cyan

# 1. Initialize Git if not exists
if (!(Test-Path ".git")) {
    Write-Host "Initializing Git repository..." -ForegroundColor Yellow
    git init
}

# 2. Add files
Write-Host "Adding files..." -ForegroundColor Cyan
git add .

# 3. Commit
Write-Host "Creating initial commit..." -ForegroundColor Green
git commit -m "Initial commit for Cloudflare deployment"

Write-Host "Git Preparation Complete!" -ForegroundColor Green
Write-Host ""
Write-Host "NEXT STEPS:" -ForegroundColor Yellow
Write-Host "1. Create a NEW repository on GitHub (e.g., 'hrms-app')."
Write-Host "2. Run the following commands in this terminal:"
Write-Host '   git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git'
Write-Host '   git branch -M main'
Write-Host '   git push -u origin main'
