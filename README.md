# Network Support 3.0 HRMS

A secure, role-based Employee Attendance and Leave Management Web Application.

## Features

- **Admin Dashboard**: User management, attendance monitoring, leave approval, holiday management.
- **User Dashboard**: Attendance punching with image capture, leave application, personal attendance history.
- **Reporting**: Export reports in PDF and CSV (Excel compatible) formats.

## Local Setup

1. **Install Dependencies**:

   ```bash
   pip install -r hrms_python/requirements.txt
   ```

2. **Run the Application**:
   ```bash
   python hrms_python/app.py
   ```
   The app will be available at `http://localhost:5000`.

## Hosting on GitHub

1. **Initialize Git**:

   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   ```

2. **Push to GitHub**:
   Create a new repository on GitHub and follow the instructions to push your local main branch.

## Deploying to Cloudflare Pages

This application is prepared for deployment using **Cloudflare Workers (Python)**.

1. **Install Wrangler**:

   ```bash
   npm install -g wrangler
   ```

2. **Deploy**:
   ```bash
   cd hrms_python
   wrangler deploy
   ```

> [!NOTE]
> For production deployment on Cloudflare, it is recommended to migrate the SQLite database to **Cloudflare D1** and file uploads to **Cloudflare R2** for persistence.
