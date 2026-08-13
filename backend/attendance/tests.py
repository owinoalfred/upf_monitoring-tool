from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from attendance.models import Station, Officer, AttendanceEvent, AttendanceRecord
from attendance.services import validate_and_process_attendance, calculate_haversine

User = get_user_model()

class AttendanceSystemTestCase(TestCase):
    def setUp(self):
        self.station = Station.objects.create(
            code="TEST_CPS",
            name="Test Central Police Station",
            latitude=0.3136,
            longitude=32.5811,
            allowed_radius_meters=100,
            district="Kampala",
            region="KampMet"
        )
        self.user = User.objects.create_user(
            username="test_officer",
            password="test_password123",
            role=User.Role.OFFICER,
            first_name="John",
            last_name="Doe"
        )
        self.officer = Officer.objects.create(
            user=self.user,
            service_number="UPF-999-TST",
            rank="Constable",
            assigned_station=self.station,
            department="General Duties"
        )

    def test_haversine_calculation(self):
        dist = calculate_haversine(0.3136, 32.5811, 0.3136, 32.5811)
        self.assertEqual(dist, 0.0)

        dist_offset = calculate_haversine(0.3136, 32.5811, 0.3146, 32.5811)
        self.assertTrue(dist_offset > 100.0)

    def test_process_attendance_verified_check_in(self):
        current_time_iso = timezone.now().isoformat()
        payload = {
            "event_type": "CHECK_IN",
            "client_timestamp": current_time_iso,
            "latitude": 0.3136,
            "longitude": 32.5811,
            "gps_accuracy": 15.0,
            "device_fingerprint": "MOCK-FP-123",
            "idempotency_key": "idemp-001",
            "signature": "MOCK-SIGN"
        }
        code, data = validate_and_process_attendance(self.officer, payload)
        self.assertEqual(code, 201)
        self.assertEqual(data["status"], "VERIFIED")

        record = AttendanceRecord.objects.get(officer=self.officer, date=timezone.now().date())
        self.assertEqual(record.status, "VERIFIED")

    def test_process_attendance_rejected_outside_geofence(self):
        current_time_iso = timezone.now().isoformat()
        payload = {
            "event_type": "CHECK_IN",
            "client_timestamp": current_time_iso,
            "latitude": 0.3194,
            "longitude": 32.5975,
            "gps_accuracy": 10.0,
            "device_fingerprint": "MOCK-FP-123",
            "idempotency_key": "idemp-002",
            "signature": "MOCK-SIGN"
        }
        code, data = validate_and_process_attendance(self.officer, payload)
        self.assertEqual(code, 400)
        self.assertEqual(data["status"], "REJECTED")

        record = AttendanceRecord.objects.get(officer=self.officer, date=timezone.now().date())
        self.assertEqual(record.status, "REJECTED")
