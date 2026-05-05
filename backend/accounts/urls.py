from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.api_login, name='login'),
    path('signup/', views.api_signup, name='signup'),
    path('logout/', views.api_logout, name='logout'),
    path('me/', views.api_me, name='me'),
    path('update-profile/', views.api_update_profile, name='update_profile'),
    path('upload-profile-image/', views.api_upload_profile_image, name='upload_profile_image'),
]

# OAuth는 선택적 - oauth.py가 있을 때만 추가
try:
    from . import oauth
    urlpatterns += [
        path('oauth/<str:provider>/start/',    oauth.oauth_start,    name='oauth_start'),
        path('oauth/<str:provider>/callback/', oauth.oauth_callback, name='oauth_callback'),
    ]
except ImportError:
    pass
