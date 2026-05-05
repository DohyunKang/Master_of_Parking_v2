# ============================================================
# Backend Dockerfile — Django + gunicorn (production-ready).
# 로컬 데모도 동일 컨테이너로 가능 (DEMO_MODE=True 기본).
# ============================================================

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DJANGO_DEBUG=False

WORKDIR /app

# OpenCV(headless) 등 시스템 의존
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . .

RUN chmod +x startup.sh

EXPOSE 8000

# docker-compose / 클라우드 모두에서 startup.sh 사용
CMD ["bash", "startup.sh"]
