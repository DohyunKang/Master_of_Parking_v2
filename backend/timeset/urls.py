from django.urls import path
from . import views

app_name = 'timeset'

urlpatterns = [
    path('me/', views.list_my_timeset, name='list'),
    path('upsert/', views.upsert_timeset, name='upsert'),
]
