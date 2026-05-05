"""
seed_demo: 시연용 초기 데이터 셋업.
  - 6명의 거주민 사용자 + car_number
  - 4주치 ParkingHistory (베이지안 모델 학습용)
  - 6개 ParkingSpace (비어있는 상태로 초기화)

실행: python manage.py seed_demo
"""
import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone

from parking_status.models import ParkingSpace, ParkingHistory, CurrentFrame
from timeset.models import TimeSet

User = get_user_model()

PLATES = [
    "52다 3682", "23마 3562", "35우 9235",
    "68오 8269", "33라 6538", "56가 9683",
]

# 차량별로 '주로 다니는 자리(선호 자리)'를 다르게 설정 → 추천이 다양해짐
PREFERRED_INDEX = {
    "52다 3682": [4, 1],
    "23마 3562": [5, 2],
    "35우 9235": [3, 6],
    "68오 8269": [1, 4],
    "33라 6538": [6, 3],
    "56가 9683": [2, 5],
}

# 차량별 평균 주차 시간 (분) — 거주민이라도 라이프스타일 다름
AVG_DURATION = {
    "52다 3682": 480,  # 8시간 (직장인)
    "23마 3562": 600,  # 10시간
    "35우 9235": 360,  # 6시간
    "68오 8269": 720,  # 12시간 (재택)
    "33라 6538": 300,  # 5시간
    "56가 9683": 540,  # 9시간
}


class Command(BaseCommand):
    help = '시연용 초기 데이터 시드'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true',
                            help='기존 데이터 삭제 후 재생성')

    def handle(self, *args, **opts):
        if opts['reset']:
            ParkingHistory.objects.all().delete()
            ParkingSpace.objects.all().delete()
            CurrentFrame.objects.all().delete()
            TimeSet.objects.all().delete()
            User.objects.filter(is_superuser=False).delete()
            self.stdout.write(self.style.WARNING('기존 데이터 삭제 완료'))

        # 1) 거주민 사용자
        for i, plate in enumerate(PLATES, 1):
            uname = f'resident{i}'
            user, created = User.objects.get_or_create(
                username=uname,
                defaults={'nickname': f'거주자{i}', 'car_number': plate},
            )
            if created:
                user.set_password('demo1234')
                user.car_number = plate
                user.nickname = f'거주자{i}'
                user.save()
                self.stdout.write(f'  + user {uname} ({plate})')

        # 2) 4주치 가짜 입출차 이력
        random.seed(42)
        now = timezone.now()
        start = now - timedelta(weeks=4)

        for plate in PLATES:
            preferred = PREFERRED_INDEX[plate]
            avg_dur = AVG_DURATION[plate]

            for d in range(28):  # 28일
                day = start + timedelta(days=d)
                # 주말은 주차 패턴 다름 (확률적으로 스킵)
                if day.weekday() >= 5 and random.random() < 0.4:
                    continue
                # 입차 시각: 평일 7~9시, 주말 10~13시
                if day.weekday() < 5:
                    entry_hour = random.choice([7, 8, 8, 9])
                else:
                    entry_hour = random.choice([10, 11, 12, 13])
                entry_minute = random.randint(0, 59)
                entry_dt = day.replace(hour=entry_hour, minute=entry_minute,
                                       second=0, microsecond=0)
                # 주차 시간: 평균 ± 30%
                duration_min = max(60, int(random.gauss(avg_dur, avg_dur * 0.2)))
                exit_dt = entry_dt + timedelta(minutes=duration_min)
                if exit_dt > now:
                    continue

                # 자리는 70% 확률로 선호자리 1, 20% 선호자리 2, 10% 다른 자리
                r = random.random()
                if r < 0.7:
                    idx = preferred[0]
                elif r < 0.9 and len(preferred) > 1:
                    idx = preferred[1]
                else:
                    idx = random.randint(1, 6)

                ParkingHistory.objects.create(
                    plate_text=plate, index=idx,
                    entry_time=entry_dt, exit_time=exit_dt,
                )

        h_count = ParkingHistory.objects.count()
        self.stdout.write(self.style.SUCCESS(f'ParkingHistory {h_count}건 생성'))

        # 3) ParkingSpace 6칸 초기화
        ParkingSpace.objects.all().delete()
        for i in range(1, 7):
            ParkingSpace.objects.create(index=i, is_occupied=False)
        self.stdout.write(self.style.SUCCESS('ParkingSpace 6칸 초기화'))

        # 4) 슈퍼유저 안내
        if not User.objects.filter(is_superuser=True).exists():
            self.stdout.write(self.style.WARNING(
                "관리자 계정은 별도로 만들어줘:\n"
                "    python manage.py createsuperuser"))

        self.stdout.write(self.style.SUCCESS('\n시드 완료. runserver 실행하면 데모 모드로 가동됨.'))
