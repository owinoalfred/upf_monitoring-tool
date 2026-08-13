import math
from decimal import Decimal
from django.utils import timezone
from .models import AttendanceEvent, AttendanceRecord, DeviceBinding, AuditLog
from .validators import calculate_haversine, validate_device_binding, validate_temporal_skew

def log_audit_event(actor, action, target_entity, ip_address, user_agent, details):
    """Utility function to log security and system events."""
    AuditLog.objects.create(
        actor=actor,
        action=action,
        target_entity=target_entity,
        ip_address=ip_address or '0.0.0.0',
        user_agent=user_agent or 'Unknown',
        details=details
    )

def validate_and_process_attendance(officer, payload, request_meta=None):
    """
    Enforces geofencing radius, temporal validation clock skews, and device binding.
    """
    event_id = payload.get('id')
    event_type = payload.get('event_type')
    client_timestamp_str = payload.get('client_timestamp')
    lat = payload.get('latitude')
    lon = payload.get('longitude')
    gps_accuracy = payload.get('gps_accuracy')
    device_fingerprint = payload.get('device_fingerprint')
    idempotency_key = payload.get('idempotency_key')
    signature = payload.get('signature', 'UNSIGNED')
    sync_status = payload.get('sync_status', 'ONLINE')

    ip_address = request_meta.get('ip_address', '0.0.0.0') if request_meta else '0.0.0.0'
    user_agent = request_meta.get('user_agent', 'Unknown') if request_meta else 'Unknown'

    # 1. Idempotency Check
    existing_event = AttendanceEvent.objects.filter(idempotency_key=idempotency_key).first()
    if existing_event:
        return 200, {
            "status": existing_event.status,
            "calculated_distance_meters": float(existing_event.calculated_distance),
            "notes": "Idempotent duplicate request accepted.",
            "event_id": str(existing_event.id)
        }

    # 2. Check Assigned Station
    station = officer.assigned_station
    if not station:
        return 400, {"error": "Officer is not assigned to any station."}

    # 3. Calculate Haversine Distance
    distance = calculate_haversine(lat, lon, station.latitude, station.longitude)
    is_outside = distance > station.allowed_radius_meters

    notes = []
    status_flag = AttendanceEvent.Status.VERIFIED

    # 4. Device Binding Verification
    valid_device, dev_notes = validate_device_binding(officer, device_fingerprint, payload.get('device_model'), ip_address, user_agent)
    if not valid_device:
        status_flag = AttendanceEvent.Status.FLAGGED
    if dev_notes:
        notes.append(dev_notes)

    # 5. Temporal Clock Skew Verification
    client_dt, valid_time, time_notes = validate_temporal_skew(client_timestamp_str, ip_address, user_agent, officer)
    if client_dt is None:
        return 400, {"error": time_notes}
    if not valid_time:
        status_flag = AttendanceEvent.Status.FLAGGED
        notes.append(time_notes)

    # 6. GPS Accuracy Audit
    if float(gps_accuracy) > 100.0:
        status_flag = AttendanceEvent.Status.FLAGGED
        notes.append(f"Suspiciously poor accuracy: {gps_accuracy}m.")

    # 7. Geofencing Evaluation
    if is_outside:
        status_flag = AttendanceEvent.Status.REJECTED
        notes.append(f"Outside station geofence by {distance - station.allowed_radius_meters:.1f} meters.")

    # 8. Manage aggregate Record and Daily State
    record_date = client_dt.date()
    record, created = AttendanceRecord.objects.get_or_create(
        officer=officer,
        date=record_date,
        defaults={'status': AttendanceRecord.Status.NOT_CHECKED_IN}
    )

    # Save attendance event
    event = AttendanceEvent.objects.create(
        attendance_record=record,
        event_type=event_type,
        client_timestamp=client_dt,
        latitude=Decimal(str(lat)),
        longitude=Decimal(str(lon)),
        gps_accuracy=Decimal(str(gps_accuracy)),
        calculated_distance=Decimal(str(distance)),
        device_fingerprint=device_fingerprint,
        sync_status=sync_status,
        idempotency_key=idempotency_key,
        signature=signature,
        status=status_flag,
        verification_notes="; ".join(notes)
    )

    # Update Daily Record Status (Attendance State Machine)
    if status_flag == AttendanceEvent.Status.VERIFIED:
        if event_type == AttendanceEvent.EventType.CHECK_IN:
            record.status = AttendanceRecord.Status.VERIFIED
        elif event_type == AttendanceEvent.EventType.CHECK_OUT:
            record.status = AttendanceRecord.Status.CHECKED_OUT
    elif status_flag == AttendanceEvent.Status.FLAGGED:
        if record.status not in [AttendanceRecord.Status.VERIFIED, AttendanceRecord.Status.CHECKED_OUT]:
            record.status = AttendanceRecord.Status.FLAGGED
    elif status_flag == AttendanceEvent.Status.REJECTED:
        if record.status not in [AttendanceRecord.Status.VERIFIED, AttendanceRecord.Status.CHECKED_OUT, AttendanceRecord.Status.FLAGGED]:
            record.status = AttendanceRecord.Status.REJECTED

    record.save()

    # Log audit event
    log_audit_event(
        officer.user, f"ATTENDANCE_{event_type}", str(event.id),
        ip_address, user_agent, f"Attendance event logged. Distance: {distance:.1f}m, status: {status_flag}"
    )

    resp_data = {
        "status": status_flag,
        "calculated_distance_meters": round(distance, 2),
        "notes": "; ".join(notes),
        "event_id": str(event.id)
    }

    if status_flag == AttendanceEvent.Status.REJECTED:
        return 400, resp_data
    return 201, resp_data
