from django.urls import path
from . import views

app_name = 'community'

urlpatterns = [
    # 공지사항
    path('notices/', views.list_notices, name='list_notices'),
    path('notices/create/', views.create_notice, name='create_notice'),
    path('notices/<int:notice_id>/delete/', views.delete_notice, name='delete_notice'),
    
    # 자유게시판
    path('posts/', views.list_posts, name='list_posts'),
    path('posts/<int:post_id>/', views.get_post, name='get_post'),
    path('posts/create/', views.create_post, name='create_post'),
    path('posts/<int:post_id>/delete/', views.delete_post, name='delete_post'),
    
    # 댓글
    path('posts/<int:post_id>/comments/', views.create_comment, name='create_comment'),
    path('comments/<int:comment_id>/delete/', views.delete_comment, name='delete_comment'),
]
