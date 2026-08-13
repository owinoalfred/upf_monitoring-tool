import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'System Administrator'
        HR = 'HR', 'HR Officer'
        COMMANDER = 'COMMANDER', 'Station/District Commander'
        OFFICER = 'OFFICER', 'Officer'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.OFFICER
    )

    def __str__(self):
        return f"{self.username} ({self.role})"
