"""
채팅 API
- 폴링 방식: 클라이언트가 주기적으로 GET 요청
- 실제 운영 시 Django Channels + WebSocket 권장
"""
import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import ChatMessage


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


def _msg_to_dict(msg, request=None):
    return {
        'id': msg.id,
        'content': msg.content,
        'author': _user_brief(msg.author, request),
        'created_at': msg.created_at.isoformat(),
    }


@require_http_methods(['GET'])
def list_messages(request):
    """최근 메시지 가져오기 (since 파라미터로 증분 가져오기 가능)"""
    since_id = request.GET.get('since', None)
    
    messages = ChatMessage.objects.select_related('author').order_by('-created_at')[:50]
    messages = list(reversed(messages))
    
    if since_id:
        try:
            since_id = int(since_id)
            messages = [m for m in messages if m.id > since_id]
        except ValueError:
            pass
    
    return JsonResponse({
        'messages': [_msg_to_dict(m, request) for m in messages]
    })


@csrf_exempt
@require_http_methods(['POST'])
def send_message(request):
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'error': 'auth_required'}, status=401)
    
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'invalid_json'}, status=400)
    
    content = data.get('content', '').strip()
    if not content:
        return JsonResponse({'ok': False, 'error': 'empty_content'}, status=400)
    
    if len(content) > 500:
        return JsonResponse({'ok': False, 'error': 'too_long'}, status=400)
    
    msg = ChatMessage.objects.create(
        author=request.user,
        content=content,
    )
    
    return JsonResponse({
        'ok': True,
        'message': _msg_to_dict(msg, request)
    })
