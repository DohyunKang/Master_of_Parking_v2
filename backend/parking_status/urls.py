from django.urls import path
from . import views

app_name = 'parking_status'

urlpatterns = [
    # 통합 API (프론트 메인)
    path('state/', views.get_state, name='state'),
    path('current-frame/', views.get_current_frame, name='current_frame'),

    # 데모 컨트롤
    path('demo/step/', views.demo_step, name='demo_step'),
    path('demo/reset/', views.demo_reset, name='demo_reset'),
    path('demo/mode/', views.demo_set_mode, name='demo_mode'),

    # 레거시 호환
    path('update_parking_data/', views.update_parking_data,
         name='update_parking_data'),
    path('get_parking_data/', views.get_parking_data_legacy,
         name='get_parking_data'),
]
