import csv
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from .models import Station, Officer, AttendanceRecord, AttendanceEvent, DeviceBinding, AuditLog
from .serializers import (
    StationSerializer, OfficerSerializer, AttendanceRecordSerializer,
    DeviceBindingSerializer, AuditLogSerializer
)
from .services import validate_and_process_attendance, log_audit_event

class IsAdminOrHR(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['ADMIN', 'HR']

class IsCommanderOrAbove(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['ADMIN', 'HR', 'COMMANDER']

class StationViewSet(viewsets.ModelViewSet):
    queryset = Station.objects.all()
    serializer_class = StationSerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            permission_classes = [permissions.IsAuthenticated]
        else:
            permission_classes = [IsAdminOrHR]
        return [permission() for permission in permission_classes]

class OfficerViewSet(viewsets.ModelViewSet):
    queryset = Officer.objects.all()
    serializer_class = OfficerSerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            permission_classes = [permissions.IsAuthenticated]
        else:
            permission_classes = [IsAdminOrHR]
        return [permission() for permission in permission_classes]

    @action(detail=False, methods=['get'], url_path='me')
    def my_profile(self, request):
        officer = getattr(request.user, 'officer_profile', None)
        if not officer:
            return Response({"error": "No officer profile bound to this account."}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(officer)
        return Response(serializer.data)

class AttendanceViewSet(viewsets.ModelViewSet):
    queryset = AttendanceRecord.objects.all().order_by('-date')
    serializer_class = AttendanceRecordSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == 'OFFICER':
            return self.queryset.filter(officer__user=user)
        elif user.role == 'COMMANDER':
            officer = getattr(user, 'officer_profile', None)
            if officer and officer.assigned_station:
                return self.queryset.filter(officer__assigned_station=officer.assigned_station)
            return self.queryset.none()
        return self.queryset

    @action(detail=False, methods=['post'], url_path='submit')
    def submit_attendance(self, request):
        officer = getattr(request.user, 'officer_profile', None)
        if not officer:
            return Response({"error": "No officer profile associated with your login credentials."}, status=status.HTTP_400_BAD_REQUEST)

        meta = {
            'ip_address': request.META.get('REMOTE_ADDR', '0.0.0.0'),
            'user_agent': request.META.get('HTTP_USER_AGENT', 'Unknown')
        }

        code, data = validate_and_process_attendance(officer, request.data, meta)
        return Response(data, status=code)

    @action(detail=False, methods=['post'], url_path='sync')
    def sync_queue(self, request):
        officer = getattr(request.user, 'officer_profile', None)
        if not officer:
            return Response({"error": "No officer profile associated with your credentials."}, status=status.HTTP_400_BAD_REQUEST)

        payload_list = request.data
        if not isinstance(payload_list, list):
            return Response({"error": "Payload must be a list of events."}, status=status.HTTP_400_BAD_REQUEST)

        meta = {
            'ip_address': request.META.get('REMOTE_ADDR', '0.0.0.0'),
            'user_agent': request.META.get('HTTP_USER_AGENT', 'Unknown')
        }

        results = []
        for payload in payload_list:
            code, data = validate_and_process_attendance(officer, payload, meta)
            results.append({
                "idempotency_key": payload.get('idempotency_key'),
                "status": data.get('status') if code in [200, 201] else "REJECTED",
                "code": code,
                "data": data
            })

        return Response(results, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='export-csv')
    def export_csv(self, request):
        if request.user.role not in ['ADMIN', 'HR', 'COMMANDER']:
            return Response({"error": "Unauthorized access to export services."}, status=status.HTTP_403_FORBIDDEN)

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="attendance_report.csv"'

        writer = csv.writer(response)
        writer.writerow(['Officer Service Number', 'Officer Name', 'Date', 'Status', 'Created At'])

        records = self.get_queryset()
        for record in records:
            writer.writerow([
                record.officer.service_number,
                f"{record.officer.rank} {record.officer.user.last_name}",
                record.date,
                record.status,
                record.created_at.isoformat()
            ])

        return response

class DeviceBindingViewSet(viewsets.ModelViewSet):
    queryset = DeviceBinding.objects.all()
    serializer_class = DeviceBindingSerializer
    permission_classes = [IsCommanderOrAbove]

class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.all().order_by('-timestamp')
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminOrHR]
