import os
import sys
import django

# Add backend root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'upf_project.settings')
django.setup()

from django.contrib.auth import get_user_model
from attendance.models import Station, Officer

User = get_user_model()

def create_seed_data():
    print("Seeding UPF system database...")

    # Create Stations
    cps_kla, _ = Station.objects.get_or_create(
        code="CPS_KLA",
        defaults={
            "name": "Kampala Central Police Station",
            "latitude": 0.3136,
            "longitude": 32.5811,
            "allowed_radius_meters": 100,
            "district": "Kampala",
            "region": "Kampala Metropolitan"
        }
    )
    print(f"Created/found Station: {cps_kla}")

    jinja_road, _ = Station.objects.get_or_create(
        code="JNJ_RD",
        defaults={
            "name": "Jinja Road Police Station",
            "latitude": 0.3194,
            "longitude": 32.5975,
            "allowed_radius_meters": 50,
            "district": "Kampala",
            "region": "KampMet East"
        }
    )
    print(f"Created/found Station: {jinja_road}")

    # Create Users and bound Officers
    roles = [
        ("admin", User.Role.ADMIN, "UPF-001-ADM", "Inspector", "Admin"),
        ("hr_officer", User.Role.HR, "UPF-002-HR", "Corporal", "HR"),
        ("commander", User.Role.COMMANDER, "UPF-003-CMD", "SP", "Commander"),
        ("officer", User.Role.OFFICER, "UPF-004-OFF", "Constable", "Officer")
    ]

    for username, role, svc_num, rank, dept in roles:
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": f"{username}@upf.go.ug",
                "role": role,
                "first_name": username.capitalize(),
                "last_name": "Test"
            }
        )
        if created:
            user.set_password("password123")
            user.save()
            print(f"Created User: {user.username}")
        else:
            print(f"User already exists: {user.username}")

        officer, o_created = Officer.objects.get_or_create(
            user=user,
            defaults={
                "service_number": svc_num,
                "rank": rank,
                "assigned_station": cps_kla,
                "department": dept
            }
        )
        if o_created:
            print(f"Created Officer Profile: {officer}")
        else:
            print(f"Officer Profile already exists: {officer}")

    print("Seeding completed successfully.")

if __name__ == '__main__':
    create_seed_data()
