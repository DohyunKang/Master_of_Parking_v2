from django.conf import settings
from django.db import models


WEEKDAY_CHOICES = [
    ('Monday', '월요일'),
    ('Tuesday', '화요일'),
    ('Wednesday', '수요일'),
    ('Thursday', '목요일'),
    ('Friday', '금요일'),
    ('Saturday', '토요일'),
    ('Sunday', '일요일'),
]


class TimeSet(models.Model):
    """사용자가 요일별로 등록한 '예정 출차 시간'."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='timesets')
    weekday = models.CharField(max_length=10, choices=WEEKDAY_CHOICES)
    exit_time = models.TimeField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'weekday')

    def __str__(self):
        return f"{self.user.username} / {self.weekday} / {self.exit_time}"
