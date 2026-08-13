from rest_framework import serializers
from .models import Station, Officer, AttendanceRecord, AttendanceEvent, DeviceBinding, AuditLog

class StationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Station
        fields = '__all__'

class OfficerSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)
    station_name = serializers.CharField(source='assigned_station.name', read_only=True)

    class Meta:
        model = Officer
        fields = ('id', 'username', 'first_name', 'last_name', 'service_number', 'rank', 'assigned_station', 'station_name', 'department', 'created_at')

class AttendanceEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = AttendanceEvent
        fields = '__all__'

class AttendanceRecordSerializer(serializers.ModelSerializer):
    events = AttendanceEventSerializer(many=True, read_only=True)
    officer_name = serializers.SerializerMethodField()

    class Meta:
        model = AttendanceRecord
        fields = ('id', 'officer', 'officer_name', 'date', 'status', 'events', 'created_at')

    def get_officer_name(self, obj):
        return f"{obj.officer.rank} {obj.officer.user.last_name}"

class DeviceBindingSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeviceBinding
        fields = '__all__'

class AuditLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = '__all__'

    def get_actor_name(self, obj):
        return obj.actor.username if obj.actor else "System"
