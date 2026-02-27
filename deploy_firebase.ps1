# Firebase Deployment Script for HRMS
Write-Host "Starting Firebase Deployment for Network Support 3.0 HRMS..." -ForegroundColor Cyan

# 1. Install Firebase CLI if not present
if (!(Get-Command firebase -ErrorAction SilentlyContinue)) {
    Write-Host "Firebase CLI not found. Installing via npm..." -ForegroundColor Yellow
    npm install -g firebase-tools
}

# 2. Sync Static Assets
Write-Host "Syncing static assets..." -ForegroundColor Cyan
if (!(Test-Path "public\static")) {
    New-Item -ItemType Directory -Path "public\static" -Force | Out-Null
}
Copy-Item -Path "hrms_python\static\*" -Destination "public\static" -Recurse -Force

# 3. Deploy
Write-Host "Deploying to Firebase..." -ForegroundColor Green
firebase deploy

Write-Host "Deployment Complete!" -ForegroundColor Green
