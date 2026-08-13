# UPF Attendance System Architecture Specification

## 1. High-Level Architecture Flow

The system coordinates the flow of attendance records from remote, offline-capable terminals up to the synchronized central SQLite WAL database through the following flow:

```
Officer Device
     ↓
Next.js PWA (React)
     ↓
Service Worker (Background Handling)
     ↓
IndexedDB Offline Queue (Persistence while offline)
     ↓
Django REST API (Validations / Cryptographic Signing Check)
     ↓
Geofencing Service (Haversine & Proximity Verification)
     ↓
SQLite WAL (Concurrent-safe Database Engine)
     ↓
Reporting & Administration Portal (CSV Generation / Audit Logs)
```

---

## 2. Component Layers

### 2.1 Presentation Layer (Frontend PWA)
- Built on **React 18** and **Next.js 14** using TypeScript.
- Packaged as a Progressive Web App (PWA) with a Service Worker.
- Interfaces with the native browser **HTML5 Geolocation API** to gather coordinates.
- Implements an **Offline Queue** with **IndexedDB** to store events when disconnected.

### 2.2 Application Logic Layer (Backend REST API)
- Implemented with **Python 3 / Django REST Framework**.
- Implements a JWT-based authentication protocol.
- Enforces strict role-based access control (RBAC).
- Analyzes coordinate precision, device configurations, and temporal synchronization values to detect spoofing.
- Calculates great-circle distance using the **Haversine formula**.

### 2.3 Data Layer (Persistence)
- Implemented using **SQLite 3**.
- Configured in **Write-Ahead Logging (WAL)** mode.
- Uses transactions, indexes on critical fields, and custom timeout triggers to avoid blocking under high concurrent loads.

---

## 3. Core Workflow

### 3.1 Attendance Submission Flow Diagram

```mermaid
sequenceDiagram
    participant Officer as Officer Device (PWA)
    participant Queue as IndexedDB Queue
    participant Server as Django REST API
    participant DB as SQLite WAL

    Officer->>Officer: Tap "Check In"
    Officer->>Officer: Fetch GPS Coordinates & Accuracy
    alt Offline
        Officer->>Queue: Sign & Write payload to IndexedDB
        Officer->>Officer: Show status "Pending Synchronization"
    else Online
        Officer->>Server: POST /api/attendance/submit
        Server->>Server: Verify Token, RBAC & Device Fingerprint
        Server->>Server: Calculate Distance via Haversine
        Server->>Server: Run Anti-Spoofing checks (Timestamp/GPS)
        alt Verified
            Server->>DB: Write event & update record to "PRESENT"
            Server->>Officer: Return Status: VERIFIED (201 Created)
        else Reject (e.g. Outside Geofence)
            Server->>DB: Write event as REJECTED
            Server->>Officer: Return Status: REJECTED (400 Bad Request)
        end
    end
```
