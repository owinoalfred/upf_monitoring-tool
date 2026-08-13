from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    StationViewSet, OfficerViewSet, AttendanceViewSet,
    DeviceBindingViewSet, AuditLogViewSet
)

router = DefaultRouter()
router.register(r'stations', StationViewSet, basename='station')
router.register(r'officers', OfficerViewSet, basename='officer')
router.register(r'attendance', AttendanceViewSet, basename='attendance')
router.register(r'devices', DeviceBindingViewSet, basename='device')
router.register(r'audit-logs', AuditLogViewSet, basename='audit-log')

urlpatterns = [
    path('', include(router.urls)),
]
