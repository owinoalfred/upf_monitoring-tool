import math
from django.utils import timezone
from .models import DeviceBinding, AttendanceEvent, AuditLog

def calculate_haversine(lat1, lon1, lat2, lon2):
    """
    Computes the spherical distance in meters between two coordinates.
    """
    lat1, lon1, lat2, lon2 = map(math.radians, [float(lat1), float(lon1), float(lat2), float(lon2)])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
    c = 2 * math.asin(math.sqrt(a))
    return c * 6371000

def validate_device_binding(officer, fingerprint, model, ip_address, user_agent):
    """
    Checks if device fingerprint is bound. Flags mismatch.
    """
    binding = DeviceBinding.objects.filter(officer=officer).first()
    if not binding:
        DeviceBinding.objects.create(
            officer=officer,
            device_fingerprint=fingerprint,
            device_model=model or 'Unknown',
            is_authorized=True
        )
        return True, "First device bound to officer profile."

    if binding.device_fingerprint != fingerprint:
        AuditLog.objects.create(
            actor=officer.user,
            action="SUSPICIOUS_DEVICE_USAGE",
            target_entity=str(officer.id),
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Submitted fingerprint: {fingerprint}, registered: {binding.device_fingerprint}"
        )
        return False, "Device fingerprint mismatch. Flagged for review."

    return True, ""

def validate_temporal_skew(client_timestamp_str, ip_address, user_agent, officer):
    """
    Detects if client device clock has been retroactively altered.
    """
    try:
        client_dt = timezone.datetime.fromisoformat(client_timestamp_str.replace('Z', '+00:00'))
    except Exception:
        return None, False, "Invalid timestamp format."

    now = timezone.now()
    skew = abs((now - client_dt).total_seconds())
    if skew > 300: # 5 minutes threshold
        AuditLog.objects.create(
            actor=officer.user,
            action="TEMPORAL_CLOCK_SKEW",
            target_entity=str(officer.id),
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Clock skew: {skew:.1f}s. Client: {client_timestamp_str}, Server: {now.isoformat()}"
        )
        return client_dt, False, f"Clock skew of {skew:.1f}s detected."

    return client_dt, True, ""
