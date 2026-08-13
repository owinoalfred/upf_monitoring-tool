# UPF Attendance PWA System Requirements Specification

## 1. Introduction
This document contains the functional and non-functional requirements extracted directly from the Uganda Police Force (UPF) automated employee attendance tracking and monitoring system research proposal, designed for a progressive web application (PWA) with a Python/Django REST Framework backend and SQLite WAL database.

---

## 2. Categorized System Requirements

### 2.1 Authentication & Authorization (AUTH, RBAC)
- **REQ-AUTH-001**: User login with secure credentials (username, password). Plaintext passwords must never be stored.
- **REQ-AUTH-002**: Token-based authentication using JSON Web Tokens (JWT) with automatic refresh.
- **REQ-AUTH-003**: Account lockout and rate limiting after multiple failed login attempts.
- **REQ-RBAC-001**: Role-Based Access Control (RBAC) enforced on the backend. The system must support roles: System Administrator, UPF Administrator, HR Officer, District/Regional Commander, Station Commander, and Officer.
- **REQ-RBAC-002**: Officer role permissions: Check in, Check out, View own attendance history, View own profile, manage authorized device.
- **REQ-RBAC-003**: Station Commander role permissions: View station attendance, review attendance exceptions, generate station reports.
- **REQ-RBAC-004**: HR Officer role permissions: View organizational attendance, generate reports, manage personnel records.
- **REQ-RBAC-005**: Administrator role permissions: Manage system configuration, manage users, manage stations, manage geofences, view security/audit logs.

### 2.2 User, Officer, & Station Management (USER, OFFI, STAT)
- **REQ-USER-001**: Creation, updating, suspension, and deletion of user accounts.
- **REQ-OFFI-001**: Association of user accounts with officer profiles containing rank, service number, department, and assigned station.
- **REQ-STAT-001**: Stations must have a Name, Code, Latitude, Longitude, allowed radius (meters), district, region, and status.
- **REQ-STAT-002**: Administrators must be able to configure geofence radius and station coordinates. Coordinates must not be hardcoded.

### 2.3 Attendance, Geofencing, & Location Security (ATT, GEO, LOC)
- **REQ-ATT-001**: Submission of check-in and check-out events.
- **REQ-ATT-002**: Attendance State Machine: Each attendance record has explicit states: `NOT_CHECKED_IN`, `CHECKED_IN`, `CHECKED_OUT`, `PENDING_SYNC`, `REJECTED`, `FLAGGED`, `VERIFIED`.
- **REQ-GEO-001**: Retrieve device coordinates using HTML5 Geolocation API.
- **REQ-GEO-002**: Backend calculation of distance between officer device and station using the Haversine formula.
- **REQ-GEO-003**: Server-side validation of geofencing radius. Reject or flag attendance events outside the allowed radius with clear failure reasons.
- **REQ-LOC-001**: Capture location accuracy, client timestamp, server timestamp, and calculated distance. Treat location coordinates as untrusted inputs.

### 2.4 Anti-Spoofing & Integrity Verification (SPOOF)
- **REQ-SPOOF-001**: Device Binding: Associate each officer account with a unique device fingerprint hash. Prevent or flag usage of unregistered devices.
- **REQ-SPOOF-002**: Temporal Validation: Compare client-submitted timestamp, server-side receive timestamp, and synchronization timestamp to detect retroactive adjustments (skew > 5 minutes).
- **REQ-SPOOF-003**: Location Accuracy Check: Flag extremely precise or static coordinates over time that signal mock/spoof software.
- **REQ-SPOOF-004**: Security Events: Create flagged security entries for auditing when suspicious behavior is detected, without blocking users from submitting legitimate entries.

### 2.5 Offline-First Architecture & Synchronization (OFF, SYNC)
- **REQ-OFF-001**: Offline operation: PWA must remain usable without network connectivity.
- **REQ-OFF-002**: Offline buffer: If offline, capture check-in/check-out events, sign the payload, and store them securely in IndexedDB.
- **REQ-OFF-003**: IndexedDB Schema: Maintain stores for `attendance_queue`, `sync_metadata`, `user_session`, and `station_cache`.
- **REQ-OFF-004**: Service Worker: Caches application shell, assets, and processes network transition.
- **REQ-SYNC-001**: Synchronization Engine: Automatically detect network restoration and sequentially flush the local queue.
- **REQ-SYNC-002**: Idempotency and Replay protection: Every event must have a unique identifier and an idempotency key to prevent double-submitting or replay attacks.
- **REQ-SYNC-003**: Robust handshaking: The client must never delete local events before receiving positive server acknowledgement (ACK).

### 2.6 Reporting, Auditing, & Administration (REP, AUD)
- **REQ-REP-001**: Generate historical attendance reports filterable by date, officer, station, district, and region.
- **REQ-REP-002**: Support CSV report exports respecting RBAC controls.
- **REQ-AUD-001**: Immutable audit logs capturing logins, logouts, check-ins, check-outs, geofence updates, and security events.

### 2.7 Database, Concurrency, & Performance (DB, PERF)
- **REQ-DB-001**: Use SQLite configured strictly in Write-Ahead Log (WAL) mode.
- **REQ-DB-002**: Enable foreign key constraints and transactional integrity.
- **REQ-PERF-001**: High concurrency support: Use optimistic concurrency, transactional retry, and configured `busy_timeout` to prevent transaction locks.

---

## 3. Requirement Traceability Matrix (RTM)

| Req ID | Component | Design Spec File | Source Code Module | Test File |
|---|---|---|---|---|
| **REQ-AUTH-001** | User Auth | `docs/authentication.md` | `backend/authentication/` | `backend/tests/test_auth.py` |
| **REQ-RBAC-001** | RBAC | `docs/authentication.md` | `backend/authentication/models.py` | `backend/tests/test_rbac.py` |
| **REQ-STAT-001** | Station | `docs/geofencing.md` | `backend/attendance/models.py` | `backend/tests/test_stations.py` |
| **REQ-GEO-002** | Haversine | `docs/geofencing.md` | `backend/attendance/services.py` | `backend/tests/test_geofence.py` |
| **REQ-SPOOF-001**| Device Binding | `docs/security.md` | `backend/attendance/validators.py` | `backend/tests/test_spoofing.py` |
| **REQ-SPOOF-002**| Temporal Check | `docs/security.md` | `backend/attendance/validators.py` | `backend/tests/test_spoofing.py` |
| **REQ-OFF-001** | Offline Queue | `docs/offline-sync.md` | `frontend/src/utils/indexedDB.ts` | `frontend/src/__tests__/offline.test.ts` |
| **REQ-SYNC-001**| Sync Engine | `docs/offline-sync.md` | `frontend/src/services/sync.ts` | `frontend/src/__tests__/sync.test.ts` |
| **REQ-DB-001**  | SQLite WAL | `docs/database.md` | `backend/upf_project/settings.py` | `backend/tests/test_concurrency.py` |
| **REQ-REP-002** | Export CSV | `docs/api.md` | `backend/attendance/views.py` | `backend/tests/test_reports.py` |
| **REQ-AUD-001** | Audit Log | `docs/security.md` | `backend/attendance/models.py` | `backend/tests/test_audit.py` |
