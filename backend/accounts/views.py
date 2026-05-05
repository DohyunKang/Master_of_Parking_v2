"""
간이 인증 API (시연용).
"""
import json

from django.contrib.auth import authenticate, login, logout, get_user_model
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db import IntegrityError

User = get_user_model()


def _user_to_dict(user, request=None):
    if not user or not user.is_authenticated:
        return None
    
    profile_image_url = None
    if user.profile_image:
        try:
            if request:
                profile_image_url = request.build_absolute_uri(user.profile_image.url)
            else:
                profile_image_url = user.profile_image.url
        except Exception:
            profile_image_url = None
    
    return {
        'id': user.id,
        'username': user.username,
        'nickname': user.nickname,
        'car_number': user.car_number,
        'profile_image': profile_image_url,
        'is_staff': user.is_staff,
    }


@csrf_exempt
@require_http_methods(['POST'])
def api_login(request):
    try:
        payload = json.loads(request.body or '{}')
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'invalid_json'}, status=400)

    username = payload.get('username')
    car_number = payload.get('car_number')
    password = payload.get('password', 'demo1234')

    user = None
    if username:
        user = authenticate(request, username=username, password=password)
    elif car_number:
        try:
            candidate = User.objects.get(car_number=car_number)
            user = authenticate(request, username=candidate.username, password=password)
        except User.DoesNotExist:
            user = None

    if user is None:
        return JsonResponse({'ok': False, 'error': 'invalid_credentials'}, status=401)

    login(request, user)
    return JsonResponse({'ok': True, 'user': _user_to_dict(user, request)})


@csrf_exempt
@require_http_methods(['POST'])
def api_signup(request):
    """회원가입"""
    try:
        payload = json.loads(request.body or '{}')
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'invalid_json'}, status=400)
    
    username = payload.get('username', '').strip()
    password = payload.get('password', '').strip()
    nickname = payload.get('nickname', '').strip()
    car_number = payload.get('car_number', '').strip()
    
    # 검증
    if not username or len(username) < 3:
        return JsonResponse({'ok': False, 'error': 'username_too_short'}, status=400)
    
    if not password or len(password) < 4:
        return JsonResponse({'ok': False, 'error': 'password_too_short'}, status=400)
    
    if not car_number:
        return JsonResponse({'ok': False, 'error': 'car_number_required'}, status=400)
    
    # 중복 검사
    if User.objects.filter(username=username).exists():
        return JsonResponse({'ok': False, 'error': 'username_taken'}, status=400)
    
    if User.objects.filter(car_number=car_number).exists():
        return JsonResponse({'ok': False, 'error': 'car_number_taken'}, status=400)
    
    try:
        user = User.objects.create_user(
            username=username,
            password=password,
            nickname=nickname or username,
            car_number=car_number,
        )
    except IntegrityError as e:
        return JsonResponse({'ok': False, 'error': str(e)}, status=400)
    
    # 자동 로그인
    login(request, user)
    return JsonResponse({'ok': True, 'user': _user_to_dict(user, request)})


@csrf_exempt
@require_http_methods(['POST'])
def api_update_profile(request):
    """프로필 수정 (닉네임, 차량번호)"""
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'error': 'auth_required'}, status=401)
    
    try:
        payload = json.loads(request.body or '{}')
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'invalid_json'}, status=400)
    
    nickname = payload.get('nickname', '').strip()
    car_number = payload.get('car_number', '').strip()
    
    if not nickname:
        return JsonResponse({'ok': False, 'error': 'nickname_required'}, status=400)
    
    if not car_number:
        return JsonResponse({'ok': False, 'error': 'car_number_required'}, status=400)
    
    # 중복 검사 (자기 자신은 제외)
    if User.objects.filter(nickname=nickname).exclude(id=request.user.id).exists():
        return JsonResponse({'ok': False, 'error': 'nickname_taken'}, status=400)
    
    if User.objects.filter(car_number=car_number).exclude(id=request.user.id).exists():
        return JsonResponse({'ok': False, 'error': 'car_number_taken'}, status=400)
    
    request.user.nickname = nickname
    request.user.car_number = car_number
    
    try:
        request.user.save()
    except IntegrityError:
        return JsonResponse({'ok': False, 'error': 'duplicate_value'}, status=400)
    
    return JsonResponse({'ok': True, 'user': _user_to_dict(request.user, request)})


@csrf_exempt
@require_http_methods(['POST'])
def api_logout(request):
    logout(request)
    return JsonResponse({'ok': True})


@require_http_methods(['GET'])
def api_me(request):
    return JsonResponse({'user': _user_to_dict(request.user, request)})


@csrf_exempt
@require_http_methods(['POST'])
def api_upload_profile_image(request):
    """프로필 사진 업로드"""
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'error': 'auth_required'}, status=401)
    
    image = request.FILES.get('image')
    if not image:
        return JsonResponse({'ok': False, 'error': 'no_image'}, status=400)
    
    # 이미지 크기 체크 (5MB 제한)
    if image.size > 5 * 1024 * 1024:
        return JsonResponse({'ok': False, 'error': 'image_too_large'}, status=400)
    
    request.user.profile_image = image
    request.user.save()
    
    return JsonResponse({'ok': True, 'user': _user_to_dict(request.user, request)})
