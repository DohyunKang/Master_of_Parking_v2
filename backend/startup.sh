#!/usr/bin/env bash
# ============================================================
# Azure App Service 시작 스크립트.
# App Service 설정 → '시작 명령'에 다음을 입력:
#   bash startup.sh
# ============================================================
set -e

echo "[startup] migrate"
python manage.py migrate --noinput

echo "[startup] collectstatic"
python manage.py collectstatic --noinput || true

# 첫 배포 후 한 번만 실행하려면 RUN_SEED=1 환경변수 설정
if [ "$RUN_SEED" = "1" ]; then
  echo "[startup] seed_demo"
  python manage.py seed_demo --reset || true
fi

echo "[startup] launching gunicorn"
exec gunicorn config.wsgi:application \
    --bind=0.0.0.0:${PORT:-8000} \
    --workers=2 \
    --threads=4 \
    --timeout=120 \
    --access-logfile - \
    --error-logfile -
