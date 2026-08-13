# UPF Automated Employee Attendance Tracking & Monitoring System (PWA)

This repository contains the complete, production-quality, fully tested, and documented progressive web application designed as an institutional employee attendance tracking and monitoring system for the Uganda Police Force (UPF).

---

## 1. Technological Stack

### Frontend PWA
- **Framework**: React / Next.js 14
- **Language**: TypeScript
- **Local Cache**: IndexedDB with atomic local buffers
- **Network Interface**: Service Workers with static resource pre-caching

### Backend API
- **Framework**: Python 3 / Django REST Framework
- **Authentication**: JWT (JSON Web Tokens)
- **Database**: SQLite 3 configured strictly in Write-Ahead Log (WAL) mode
- **Calculations**: Native Haversine sphere formula calculation

---

## 2. Core Security Controls

- **Device Binding**: Accounts are statically registered to their original device fingerprint on first login. Mismatches generate alerts.
- **Clock Skew Detection**: Validates timestamp discrepancies (tolerance: < 300 seconds) against actual server time.
- **Haversine Geofencing**: Server-authoritative radial limit verification.

---

## 3. Installation and Deployment Instructions

### Option A: Docker Compose (Quickstart)
Ensure you have Docker and Docker-Compose installed:

```bash
docker-compose up --build
```
This builds and spins up:
- The backend API listening on `http://localhost:8000`
- The Frontend application on `http://localhost:3000`

### Option B: Local Manual Run

#### 1. Backend Setup
Make sure you have Python 3 installed:
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
python3 manage.py makemigrations authentication attendance
python3 manage.py migrate
python3 seed.py # Seeds default stations and users
python3 manage.py runserver 8000
```

#### 2. Frontend Setup
Make sure you have Node.js 18+ installed:
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` to view the application.

---

## 4. Running Backend Concurrency & Verification Tests

To execute Backend unit, geofencing, temporal validation, and WAL concurrency lock simulations, run:

```bash
DJANGO_SETTINGS_MODULE=upf_project.settings PYTHONPATH=backend python3 -m pytest backend/attendance/tests.py backend/attendance/test_concurrency.py
```
