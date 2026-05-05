"""
Django settings — 로컬과 클라우드 배포 모두 지원.

[운용 모드]
 1) 로컬 개발: .env 없이도 그대로 동작 (DEBUG=True 기본).
 2) 클라우드 배포: 환경변수만 채우면 production-ready
    (DEBUG=False, ALLOWED_HOSTS, SECRET_KEY, CORS, OAuth 키 등).

[설계 원칙]
 - secrets는 환경변수로만. 키가 비어있어도 코드 자체는 동작.
 - OpenCV/sklearn 등 보조 라이브러리는 선택 의존 → 임포트 실패해도 앱 가동.
"""

from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------
# .env 자동 로드 (python-dotenv가 있으면 사용, 없으면 무시)
# ---------------------------------------------------------------
try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / '.env')
except ImportError:
    pass


def env(key: str, default: str = '') -> str:
    return os.environ.get(key, default).strip()


def env_bool(key: str, default: bool) -> bool:
    v = os.environ.get(key)
    if v is None:
        return default
    return v.strip().lower() in ('1', 'true', 'yes', 'on')


# ---------------------------------------------------------------
# 보안 / 디버그
# ---------------------------------------------------------------
SECRET_KEY = env('DJANGO_SECRET_KEY') or 'django-insecure-LOCAL-DEMO-KEY-DO-NOT-USE-IN-PRODUCTION'
DEBUG = env_bool('DJANGO_DEBUG', True)

_allowed = env('DJANGO_ALLOWED_HOSTS', '*')
ALLOWED_HOSTS = [h.strip() for h in _allowed.split(',') if h.strip()] if _allowed != '*' else ['*']


# ---------------------------------------------------------------
# 앱 / 미들웨어
# ---------------------------------------------------------------
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'corsheaders',
    'parking_status',
    'accounts',
    'timeset',
    'community',
    'chat',  
]


def _build_middleware():
    mw = [
        'corsheaders.middleware.CorsMiddleware',
        'django.middleware.security.SecurityMiddleware',
    ]
    # whitenoise는 선택 의존 — 없으면 스킵 (로컬 개발에서 안 깔아도 OK)
    try:
        import whitenoise  # noqa: F401
        mw.append('whitenoise.middleware.WhiteNoiseMiddleware')
    except ImportError:
        pass
    mw += [
        'django.contrib.sessions.middleware.SessionMiddleware',
        'django.middleware.common.CommonMiddleware',
        'django.middleware.csrf.CsrfViewMiddleware',
        'django.contrib.auth.middleware.AuthenticationMiddleware',
        'django.contrib.messages.middleware.MessageMiddleware',
        'django.middleware.clickjacking.XFrameOptionsMiddleware',
    ]
    return mw


MIDDLEWARE = _build_middleware()

ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'

TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [],
    'APP_DIRS': True,
    'OPTIONS': {
        'context_processors': [
            'django.template.context_processors.debug',
            'django.template.context_processors.request',
            'django.contrib.auth.context_processors.auth',
            'django.contrib.messages.context_processors.messages',
        ],
    },
}]


# ---------------------------------------------------------------
# DB — 기본 SQLite, DATABASE_URL 있으면 그것 사용 (Azure Postgres 등)
# ---------------------------------------------------------------
DATABASE_URL = env('DATABASE_URL')
if DATABASE_URL:
    try:
        import dj_database_url
        DATABASES = {'default': dj_database_url.parse(DATABASE_URL, conn_max_age=600)}
    except ImportError:
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': BASE_DIR / 'db.sqlite3',
            }
        }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_USER_MODEL = 'accounts.User'


# ---------------------------------------------------------------
# i18n / TZ
# ---------------------------------------------------------------
LANGUAGE_CODE = 'ko-kr'
TIME_ZONE = env('DJANGO_TIMEZONE', 'Asia/Seoul')
USE_I18N = True
USE_TZ = True


# ---------------------------------------------------------------
# 정적 / 미디어
# ---------------------------------------------------------------
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# whitenoise가 설치된 경우에만 압축 매니페스트 스토리지 사용
try:
    import whitenoise  # noqa: F401
    STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
except ImportError:
    pass

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ---------------------------------------------------------------
# CORS / CSRF
# ---------------------------------------------------------------
_cors_origins = env(
    'CORS_ALLOWED_ORIGINS',
    'http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000',
)
CORS_ALLOWED_ORIGINS = [o.strip() for o in _cors_origins.split(',') if o.strip()]
CORS_ALLOW_CREDENTIALS = True

CSRF_TRUSTED_ORIGINS = [o for o in CORS_ALLOWED_ORIGINS if o]


# ---------------------------------------------------------------
# 시연/데모 모드
# ---------------------------------------------------------------
DEMO_MODE = env_bool('DEMO_MODE', True)
DEMO_FRAME_INTERVAL_SECONDS = int(env('DEMO_FRAME_INTERVAL_SECONDS', '3'))
DEMO_FRAMES_DIR = BASE_DIR / 'demo_assets' / 'frames'


# ---------------------------------------------------------------
# 운영 환경 보안 강화 (DEBUG=False일 때만)
# ---------------------------------------------------------------
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_HSTS_SECONDS = 0
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'


# ---------------------------------------------------------------
# 비밀번호 검증
# ---------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# ---------------------------------------------------------------
# OAuth / 외부 키 (.env 미설정 시 해당 기능만 503; 앱 정상 가동)
# ---------------------------------------------------------------
KAKAO_REST_API_KEY   = env('KAKAO_REST_API_KEY')
KAKAO_CLIENT_SECRET  = env('KAKAO_CLIENT_SECRET')
GOOGLE_CLIENT_ID     = env('GOOGLE_CLIENT_ID')
GOOGLE_CLIENT_SECRET = env('GOOGLE_CLIENT_SECRET')
GOOGLE_MAPS_API_KEY  = env('GOOGLE_MAPS_API_KEY')

FRONTEND_BASE_URL = env('FRONTEND_BASE_URL', 'http://localhost:5173')


# ---------------------------------------------------------------
# 로깅 (기본 콘솔 출력)
# ---------------------------------------------------------------
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {'format': '[%(asctime)s] %(levelname)s %(name)s :: %(message)s'},
    },
    'handlers': {
        'console': {'class': 'logging.StreamHandler', 'formatter': 'standard'},
    },
    'root': {'handlers': ['console'], 'level': 'INFO'},
    'loggers': {
        'parking_status': {'handlers': ['console'], 'level': 'INFO', 'propagate': False},
    },
}
