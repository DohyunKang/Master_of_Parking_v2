from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    path('messages/', views.list_messages, name='list_messages'),
    path('send/', views.send_message, name='send_message'),
]
