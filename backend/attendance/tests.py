from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework import status
from attendance.models import Station, Officer, AttendanceEvent, AttendanceRecord, DeviceBinding, AuditLog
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

    def test_clock_skew_flagging(self):
        # Create an offset timestamp of more than 5 minutes
        skewed_time = (timezone.now() - timezone.timedelta(minutes=10)).isoformat()
        payload = {
            "event_type": "CHECK_IN",
            "client_timestamp": skewed_time,
            "latitude": 0.3136,
            "longitude": 32.5811,
            "gps_accuracy": 15.0,
            "device_fingerprint": "MOCK-FP-123",
            "idempotency_key": "idemp-003",
            "signature": "MOCK-SIGN"
        }
        code, data = validate_and_process_attendance(self.officer, payload)
        self.assertEqual(code, 201)
        self.assertEqual(data["status"], "FLAGGED") # Due to clock skew

    def test_device_fingerprint_binding_mismatch(self):
        # Pre-bind the officer to "DEVICE-A"
        DeviceBinding.objects.create(
            officer=self.officer,
            device_fingerprint="DEVICE-A",
            is_authorized=True
        )

        # Attempt login using "DEVICE-B"
        payload = {
            "event_type": "CHECK_IN",
            "client_timestamp": timezone.now().isoformat(),
            "latitude": 0.3136,
            "longitude": 32.5811,
            "gps_accuracy": 15.0,
            "device_fingerprint": "DEVICE-B",
            "idempotency_key": "idemp-004",
            "signature": "MOCK-SIGN"
        }
        code, data = validate_and_process_attendance(self.officer, payload)
        self.assertEqual(code, 201)
        self.assertEqual(data["status"], "FLAGGED") # Flags fingerprint mismatches

        # Verify audit logs captured the security trigger
        logs = AuditLog.objects.filter(action="SUSPICIOUS_DEVICE_USAGE")
        self.assertTrue(logs.exists())


class AttendanceSystemAPITestCase(APITestCase):
    def setUp(self):
        self.station = Station.objects.create(
            code="TEST_CPS_API",
            name="Test Central Police Station API",
            latitude=0.3136,
            longitude=32.5811,
            allowed_radius_meters=100,
            district="Kampala",
            region="KampMet"
        )
        self.user = User.objects.create_user(
            username="test_officer_api",
            password="test_password123",
            role=User.Role.OFFICER,
            first_name="Jane",
            last_name="Doe"
        )
        self.officer = Officer.objects.create(
            user=self.user,
            service_number="UPF-888-TST",
            rank="Constable",
            assigned_station=self.station,
            department="General Duties"
        )

    def test_auth_login_api(self):
        url = "/api/auth/login/"
        data = {
            "username": "test_officer_api",
            "password": "test_password123"
        }
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertEqual(response.data["user"]["role"], "OFFICER")

    def test_submit_attendance_api(self):
        # Authenticate client session
        self.client.force_authenticate(user=self.user)
        url = "/api/attendance/submit/"
        data = {
            "event_type": "CHECK_IN",
            "client_timestamp": timezone.now().isoformat(),
            "latitude": 0.3136,
            "longitude": 32.5811,
            "gps_accuracy": 15.0,
            "device_fingerprint": "MOCK-FP-API",
            "idempotency_key": "idemp-api-001",
            "signature": "MOCK-SIGN"
        }
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "VERIFIED")
