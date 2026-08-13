import uuid
from django.db import models
from django.conf import settings

class Station(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=50, unique=True, db_index=True)
    name = models.CharField(max_length=100)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    allowed_radius_meters = models.IntegerField(default=50)
    district = models.CharField(max_length=100)
    region = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.code})"

class Officer(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='officer_profile')
    service_number = models.CharField(max_length=50, unique=True, db_index=True)
    rank = models.CharField(max_length=50)
    assigned_station = models.ForeignKey(Station, on_delete=models.SET_NULL, null=True, blank=True, related_name='officers')
    department = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.rank} {self.user.last_name} ({self.service_number})"

class AttendanceRecord(models.Model):
    class Status(models.TextChoices):
        NOT_CHECKED_IN = 'NOT_CHECKED_IN', 'Not Checked In'
        CHECKED_IN = 'CHECKED_IN', 'Checked In'
        CHECKED_OUT = 'CHECKED_OUT', 'Checked Out'
        PENDING_SYNC = 'PENDING_SYNC', 'Pending Synchronization'
        REJECTED = 'REJECTED', 'Rejected'
        FLAGGED = 'FLAGGED', 'Flagged'
        VERIFIED = 'VERIFIED', 'Verified'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    officer = models.ForeignKey(Officer, on_delete=models.CASCADE, related_name='attendance_records', db_index=True)
    date = models.DateField(db_index=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NOT_CHECKED_IN)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('officer', 'date')

    def __str__(self):
        return f"{self.officer.service_number} - {self.date} - {self.status}"

class AttendanceEvent(models.Model):
    class EventType(models.TextChoices):
        CHECK_IN = 'CHECK_IN', 'Check In'
        CHECK_OUT = 'CHECK_OUT', 'Check Out'

    class Status(models.TextChoices):
        VERIFIED = 'VERIFIED', 'Verified'
        FLAGGED = 'FLAGGED', 'Flagged'
        REJECTED = 'REJECTED', 'Rejected'

    class SyncStatus(models.TextChoices):
        ONLINE = 'ONLINE', 'Online'
        OFFLINE_SYNCED = 'OFFLINE_SYNCED', 'Offline Synced'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attendance_record = models.ForeignKey(AttendanceRecord, on_delete=models.CASCADE, related_name='events', null=True, blank=True)
    event_type = models.CharField(max_length=15, choices=EventType.choices)
    client_timestamp = models.DateTimeField()
    server_timestamp = models.DateTimeField(auto_now_add=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    gps_accuracy = models.DecimalField(max_digits=5, decimal_places=2)
    calculated_distance = models.DecimalField(max_digits=10, decimal_places=2)
    device_fingerprint = models.CharField(max_length=128, db_index=True)
    sync_status = models.CharField(max_length=20, choices=SyncStatus.choices, default=SyncStatus.ONLINE)
    idempotency_key = models.CharField(max_length=128, unique=True, db_index=True)
    signature = models.CharField(max_length=256)
    status = models.CharField(max_length=20, choices=Status.choices)
    verification_notes = models.TextField(null=True, blank=True)

    def __str__(self):
        return f"{self.event_type} - {self.status} ({self.client_timestamp})"

class DeviceBinding(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    officer = models.ForeignKey(Officer, on_delete=models.CASCADE, related_name='device_bindings')
    device_fingerprint = models.CharField(max_length=128, unique=True, db_index=True)
    device_model = models.CharField(max_length=100, null=True, blank=True)
    is_authorized = models.BooleanField(default=True)
    authorized_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.officer.service_number} <-> {self.device_fingerprint[:8]}"

class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='actions')
    action = models.CharField(max_length=100)
    target_entity = models.CharField(max_length=100, null=True, blank=True)
    ip_address = models.CharField(max_length=45)
    user_agent = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    details = models.TextField()

    def __str__(self):
        return f"{self.actor} - {self.action} ({self.timestamp})"
