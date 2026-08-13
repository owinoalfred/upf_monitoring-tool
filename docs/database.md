# Database Schema and SQLite WAL Specification

## 1. Introduction
The database layer uses SQLite configured strictly in Write-Ahead Logging (WAL) mode. This layout is selected to provide low overhead, concurrent reader-writer access, and simple physical file packaging suitable for Uganda Police Force (UPF) local outposts.

---

## 2. Schema Structure

```mermaid
erDiagram
    User ||--o| Officer : "has profile"
    Officer ||--o{ DeviceBinding : "registers"
    Officer }|--|| Station : "assigned to"
    Officer ||--o{ AttendanceRecord : "submits"
    AttendanceRecord ||--o{ AttendanceEvent : "includes"
    User ||--o{ AuditLog : "initiates"
```

---

## 3. Data Dictionary

### 3.1 `authentication_user`
Stores primary credentials, role classifications, and state attributes.

- `id`: UUID (Primary Key)
- `username`: VARCHAR(150) (Unique, Indexed)
- `password`: VARCHAR(128)
- `role`: VARCHAR(20) (`ADMIN`, `HR`, `COMMANDER`, `OFFICER`)
- `is_active`: BOOLEAN
- `date_joined`: TIMESTAMP

### 3.2 `attendance_officer`
Links user account with police officer service parameters.

- `id`: UUID (Primary Key)
- `user_id`: UUID (Foreign Key to `authentication_user.id`, Unique)
- `service_number`: VARCHAR(50) (Unique, Indexed)
- `rank`: VARCHAR(50)
- `assigned_station_id`: UUID (Foreign Key to `attendance_station.id`, Nullable)
- `department`: VARCHAR(100)

### 3.3 `attendance_station`
Defines station geographic anchor point, allowable radius boundary, and code.

- `id`: UUID (Primary Key)
- `code`: VARCHAR(50) (Unique, Indexed)
- `name`: VARCHAR(100)
- `latitude`: DECIMAL(9,6)
- `longitude`: DECIMAL(9,6)
- `allowed_radius_meters`: INTEGER
- `district`: VARCHAR(100)
- `region`: VARCHAR(100)

### 3.4 `attendance_attendancerecord`
Aggregates check-in/check-out events to record work presence for a specific date.

- `id`: UUID (Primary Key)
- `officer_id`: UUID (Foreign Key to `attendance_officer.id`, Indexed)
- `date`: DATE (Indexed)
- `status`: VARCHAR(20) (`PRESENT`, `ABSENT`, `LATE`, `FLAGGED`, `REJECTED`)
- `created_at`: TIMESTAMP

- *Constraint*: Unique index on `(officer_id, date)`.

### 3.5 `attendance_attendanceevent`
Immutable historical record for an individual location check-in or check-out event.

- `id`: UUID (Primary Key)
- `attendance_record_id`: UUID (Foreign Key to `attendance_attendancerecord.id`, Nullable)
- `event_type`: VARCHAR(15) (`CHECK_IN`, `CHECK_OUT`)
- `client_timestamp`: TIMESTAMP
- `server_timestamp`: TIMESTAMP
- `latitude`: DECIMAL(9,6)
- `longitude`: DECIMAL(9,6)
- `gps_accuracy`: DECIMAL(5,2)
- `calculated_distance`: DECIMAL(10,2)
- `device_fingerprint`: VARCHAR(128) (Indexed)
- `sync_status`: VARCHAR(20) (`ONLINE`, `OFFLINE_SYNCED`)
- `idempotency_key`: VARCHAR(128) (Unique, Indexed)
- `signature`: VARCHAR(256)
- `status`: VARCHAR(20) (`VERIFIED`, `FLAGGED`, `REJECTED`)
- `verification_notes`: TEXT

### 3.6 `attendance_devicebinding`
Registers and locks an officer's account to a single device.

- `id`: UUID (Primary Key)
- `officer_id`: UUID (Foreign Key to `attendance_officer.id`)
- `device_fingerprint`: VARCHAR(128) (Unique, Indexed)
- `device_model`: VARCHAR(100)
- `is_authorized`: BOOLEAN
- `authorized_at`: TIMESTAMP

### 3.7 `attendance_auditlog`
Monitors administrative system alterations and secure operations.

- `id`: UUID (Primary Key)
- `actor_id`: UUID (Foreign Key to `authentication_user.id`, Nullable)
- `action`: VARCHAR(100)
- `target_entity`: VARCHAR(100)
- `ip_address`: VARCHAR(45)
- `user_agent`: TEXT
- `timestamp`: TIMESTAMP
- `details`: TEXT

---

## 4. SQLite WAL Mode Configuration
To enable concurrency support during shift change peaks, we configure:
- `PRAGMA journal_mode=WAL;` (Enables simultaneous readers and writer).
- `PRAGMA busy_timeout=30000;` (Waits up to 30 seconds before throwing lock exception).
- `PRAGMA foreign_keys=ON;` (Enforces referential integrity).
- `PRAGMA synchronous=NORMAL;` (Optimizes file flushing cycles).
