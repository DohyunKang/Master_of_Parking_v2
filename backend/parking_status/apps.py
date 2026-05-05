from django.apps import AppConfig
from django.conf import settings
import os
import sys


class ParkingStatusConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'parking_status'

    def ready(self):
        # runserver 자동리로드의 메인 프로세스에선 ready가 두 번 호출됨.
        # 자식 프로세스(RUN_MAIN=true)에서만 데모 스레드를 실행.
        if os.environ.get('RUN_MAIN') != 'true' and 'runserver' in sys.argv:
            return
        # migrate/makemigrations 등 management 명령에서는 스킵
        for skip in ('makemigrations', 'migrate', 'collectstatic',
                     'createsuperuser', 'shell', 'test',
                     'seed_demo'):
            if skip in sys.argv:
                return

        if getattr(settings, 'DEMO_MODE', False):
            from .mock_camera import start_mock_camera_thread
            start_mock_camera_thread()
