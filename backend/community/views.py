"""
게시판 API
- 공지사항: 관리자(is_staff)만 작성/수정/삭제, 전체 조회
- 자유게시판: 로그인 사용자 누구나 작성, 본인 글만 수정/삭제
- 댓글: 로그인 사용자 작성 가능
"""
import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import Notice, Post, Comment


def _require_login(request):
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'error': 'auth_required'}, status=401)
    return None


def _user_brief(user, request=None):
    if not user:
        return None
    profile_image_url = None
    if user.profile_image:
        try:
            profile_image_url = request.build_absolute_uri(user.profile_image.url) if request else user.profile_image.url
        except Exception:
            profile_image_url = None
    return {
        'id': user.id,
        'username': user.username,
        'nickname': user.nickname or user.username,
        'profile_image': profile_image_url,
    }


def _notice_to_dict(notice, request=None):
    return {
        'id': notice.id,
        'title': notice.title,
        'content': notice.content,
        'author': _user_brief(notice.author, request),
        'is_important': notice.is_important,
        'created_at': notice.created_at.isoformat(),
    }


def _post_to_dict(post, request=None, include_comments=False):
    data = {
        'id': post.id,
        'title': post.title,
        'content': post.content,
        'author': _user_brief(post.author, request),
        'views': post.views,
        'comment_count': post.comments.count(),
        'created_at': post.created_at.isoformat(),
    }
    if include_comments:
        data['comments'] = [
            _comment_to_dict(c, request) for c in post.comments.all()
        ]
    return data


def _comment_to_dict(comment, request=None):
    return {
        'id': comment.id,
        'content': comment.content,
        'author': _user_brief(comment.author, request),
        'created_at': comment.created_at.isoformat(),
    }


# ===========================================================
# 공지사항
# ===========================================================
@require_http_methods(['GET'])
def list_notices(request):
    notices = Notice.objects.all()
    return JsonResponse({
        'notices': [_notice_to_dict(n, request) for n in notices]
    })


@csrf_exempt
@require_http_methods(['POST'])
def create_notice(request):
    err = _require_login(request)
    if err: return err
    
    if not request.user.is_staff:
        return JsonResponse({'ok': False, 'error': 'admin_required'}, status=403)
    
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'invalid_json'}, status=400)
    
    title = data.get('title', '').strip()
    content = data.get('content', '').strip()
    is_important = data.get('is_important', False)
    
    if not title or not content:
        return JsonResponse({'ok': False, 'error': 'missing_fields'}, status=400)
    
    notice = Notice.objects.create(
        title=title,
        content=content,
        author=request.user,
        is_important=is_important,
    )
    
    return JsonResponse({
        'ok': True,
        'notice': _notice_to_dict(notice, request)
    })


@csrf_exempt
@require_http_methods(['DELETE'])
def delete_notice(request, notice_id):
    err = _require_login(request)
    if err: return err
    
    if not request.user.is_staff:
        return JsonResponse({'ok': False, 'error': 'admin_required'}, status=403)
    
    notice = get_object_or_404(Notice, id=notice_id)
    notice.delete()
    return JsonResponse({'ok': True})


# ===========================================================
# 자유게시판
# ===========================================================
@require_http_methods(['GET'])
def list_posts(request):
    posts = Post.objects.all()
    return JsonResponse({
        'posts': [_post_to_dict(p, request) for p in posts]
    })


@require_http_methods(['GET'])
def get_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    # 조회수 증가
    post.views += 1
    post.save(update_fields=['views'])
    return JsonResponse({
        'post': _post_to_dict(post, request, include_comments=True)
    })


@csrf_exempt
@require_http_methods(['POST'])
def create_post(request):
    err = _require_login(request)
    if err: return err
    
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'invalid_json'}, status=400)
    
    title = data.get('title', '').strip()
    content = data.get('content', '').strip()
    
    if not title or not content:
        return JsonResponse({'ok': False, 'error': 'missing_fields'}, status=400)
    
    post = Post.objects.create(
        title=title,
        content=content,
        author=request.user,
    )
    
    return JsonResponse({
        'ok': True,
        'post': _post_to_dict(post, request)
    })


@csrf_exempt
@require_http_methods(['DELETE'])
def delete_post(request, post_id):
    err = _require_login(request)
    if err: return err
    
    post = get_object_or_404(Post, id=post_id)
    
    # 본인 또는 관리자만 삭제 가능
    if post.author != request.user and not request.user.is_staff:
        return JsonResponse({'ok': False, 'error': 'permission_denied'}, status=403)
    
    post.delete()
    return JsonResponse({'ok': True})


# ===========================================================
# 댓글
# ===========================================================
@csrf_exempt
@require_http_methods(['POST'])
def create_comment(request, post_id):
    err = _require_login(request)
    if err: return err
    
    post = get_object_or_404(Post, id=post_id)
    
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'invalid_json'}, status=400)
    
    content = data.get('content', '').strip()
    if not content:
        return JsonResponse({'ok': False, 'error': 'missing_content'}, status=400)
    
    comment = Comment.objects.create(
        post=post,
        author=request.user,
        content=content,
    )
    
    return JsonResponse({
        'ok': True,
        'comment': _comment_to_dict(comment, request)
    })


@csrf_exempt
@require_http_methods(['DELETE'])
def delete_comment(request, comment_id):
    err = _require_login(request)
    if err: return err
    
    comment = get_object_or_404(Comment, id=comment_id)
    
    if comment.author != request.user and not request.user.is_staff:
        return JsonResponse({'ok': False, 'error': 'permission_denied'}, status=403)
    
    comment.delete()
    return JsonResponse({'ok': True})
