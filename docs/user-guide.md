# UPF Automated Employee Attendance System User Guide

This user guide explains how each designated user role interacts with and operates the Uganda Police Force (UPF) Attendance PWA platform.

---

## 1. System Roles Overview

The system implements Role-Based Access Control (RBAC) across four primary institutional roles:
- **Officer**: The active field personnel checking in and checking out.
- **Station Commander**: Direct operational supervisor managing active station rosters and spatial check alerts.
- **HR Officer**: Administrative controller managing personnel files, service allocations, and organizational attendance sheets.
- **System Administrator**: Overall technical system manager supervising system parameters, geofences, and immutable security audit logs.

---

## 2. Officer Workflow (Daily Check-in & Check-out)

The Officer interacts primarily with the Progressive Web Application (PWA) layout designed for smartphones.

### Step 1: Accessing the PWA
1. Open the browser and go to `http://localhost:3000`.
2. Logging in with credentials (e.g., username: `officer`, password: `password123`).
3. If internet access is not available (OFFLINE status), the system will alert the user and proceed to save events locally in **IndexedDB**.

### Step 2: Checking In
1. When arriving at the station, click the **Check In** button.
2. The browser Geolocation API will query high-accuracy coordinates.
3. If the officer is inside the station's configured circular boundary (e.g., within 100 meters), the check-in is logged as **VERIFIED**.
4. If outside the station coordinates, the entry is rejected as **REJECTED** and the distance from the boundary is displayed.

### Step 3: Operating Offline
1. If checking in with poor coverage:
   - The check-in details are securely signed and placed in the IndexedDB buffer.
   - Status will display: **OFFLINE - Saved locally**.
2. When the network is restored, click **Force Queue Sync** (or let the automated background polling handle it) to sequential-flush entries to the backend without data loss.

### Step 4: Checking Out
1. At the end of the shift, tap **Check Out** on the dashboard to register checkout confirmation.

---

## 3. Station Commander Workflow

The Station Commander reviews compliance rosters, exceptions, and anomalies.

### Step 1: Login
- Log in using command credentials (e.g., username: `commander`, password: `password123`).

### Step 2: Review Attendance Roster
- The landing dashboard shows daily attendance status for officers assigned to your station.
- Statuses:
  - **VERIFIED**: Check-in validated successfully.
  - **FLAGGED**: Clock skews, accuracy issues, or device binding mismatches occurred.
  - **REJECTED**: Location checks failed.

### Step 3: Manage Exceptions
- Review flagged alerts (e.g., device mismatches or clock deviations), confirm physical presence, and clear exceptions.

---

## 4. HR Officer Workflow

The HR Officer manages force profiles, ranks, and structural rosters.

### Step 1: Manage Personnel Profiles
- Navigate to `http://localhost:8000/admin/attendance/officer/` to register new officers, assign ranks, update service departments, and locate assigned stations.

### Step 2: System Reports
- Filter global attendance matrices by dates, districts, or departments.
- Click **Export CSV** to download analytical reports for national force distribution audits.

---

## 5. System Administrator Workflow

Administrators configure the environment and maintain security compliance.

### Step 1: Station & Geofence Parameter Configuration
- Set coordinates and circular radii (meters) for any station via `http://localhost:8000/api/stations/`. Coordinates are dynamic and authoritative.

### Step 2: Security Audit Logs
- Monitor `http://localhost:8000/api/audit-logs/` to track device bindings, suspicious activity alerts, clock alterations, and administrative geofence updates.
