from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/parking/', include('parking_status.urls')),
    path('api/accounts/', include('accounts.urls')),
    path('api/timeset/', include('timeset.urls')),
    path('api/community/', include('community.urls')),
    path('api/chat/', include('chat.urls')),
]

# 데모 프레임/미디어 서빙 (DEBUG 한정)
if settings.DEBUG:
    urlpatterns += static('/frames/', document_root=settings.DEMO_FRAMES_DIR)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
