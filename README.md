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

## Deployment (Firebase Spark/Free Plan)

This application is now migrated to a **Serverless Static Architecture** to support the Firebase Free (Spark) plan.

### 1. Firebase Console Setup

1. Create a project at [Firebase Console](https://console.firebase.google.com/).
2. Enable **Email/Password Authentication**.
3. Create a **Cloud Firestore** database in test mode.
4. Enable **Firebase Storage**.
5. Copy your **Firebase Config** (from Project Settings > Web App) into `public/js/firebase-config.js`.

### 2. Local Setup & Deployment

1. Install Firebase CLI:
   ```bash
   npm install -g firebase-tools
   ```
2. Login and Initialize:

   ```bash
   firebase login
   firebase init hosting
   ```

   _Select your project and use `public` as the directory._

3. Deploy:
   ```bash
   firebase deploy
   ```

### 3. Data Structure (Firestore)

- **users**: Collection with document ID = User UID. Fields: `name`, `role`, `email`.
- **leave_balances**: Collection with document ID = User UID. Fields: `cl`, `pl`, `sl`, etc.
- **attendance**: Collection with docs tracking daily punches.
- **leaves**: Collection for leave applications.
