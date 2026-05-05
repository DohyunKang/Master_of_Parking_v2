from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    원본 프로젝트는 Django 기본 User에 car_number 필드를 사후 추가한
    형태였음. 본 버전에서는 처음부터 AbstractUser를 상속해 명시적으로 둠.
    """
    nickname = models.CharField(max_length=30, blank=True)
    car_number = models.CharField(max_length=20, unique=True, null=True, blank=True)
    profile_image = models.ImageField(upload_to='profile/', null=True, blank=True)

    def __str__(self):
        return f"{self.username} ({self.car_number or '미등록'})"
