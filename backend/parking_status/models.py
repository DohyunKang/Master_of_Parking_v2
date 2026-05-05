from django.db import models
from django.utils import timezone


class ParkingSpace(models.Model):
    """현재 6개 주차면의 실시간 상태."""
    index = models.IntegerField(unique=True)
    plate_text = models.CharField(max_length=20, null=True, blank=True)
    entry_time = models.DateTimeField(null=True, blank=True)
    exit_time = models.DateTimeField(null=True, blank=True)
    is_occupied = models.BooleanField(default=False)
    is_visitor = models.BooleanField(default=False)  # 외부차량 플래그

    class Meta:
        ordering = ['index']

    def __str__(self):
        s = '점유' if self.is_occupied else '비어있음'
        return f"#{self.index} {self.plate_text or '-'} ({s})"


class ParkingHistory(models.Model):
    """과거 입출차 이력. 베이지안 예측의 학습 데이터."""
    plate_text = models.CharField(max_length=20)
    index = models.IntegerField()
    entry_time = models.DateTimeField()
    exit_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-entry_time']

    def __str__(self):
        return f"H#{self.index} {self.plate_text} {self.entry_time:%m/%d %H:%M}"


class CurrentFrame(models.Model):
    """
    데모 모드에서 '지금 카메라가 보고 있는 프레임'을 가리키는 단일 레코드.
    원본 시스템에선 외부 카메라 클라이언트가 매번 새 이미지를 업로드했음.
    """
    image_path = models.CharField(max_length=300)  # /frames/xxx.png 형태
    captured_at = models.DateTimeField(default=timezone.now)
    note = models.CharField(max_length=200, blank=True, default='')

    @classmethod
    def get_latest(cls):
        return cls.objects.order_by('-id').first()
