"""
Parking Status — API endpoints

[변경점]
 - DRF 미사용 (의존성 최소화). 그냥 JsonResponse + json.loads.
 - 새 통합 엔드포인트 /state/, /current-frame/, /demo/* 추가
 - 기존 update_parking_data/ get_parking_data/ 호환 유지
   (외부 카메라 클라이언트가 다시 붙어도 동작)
"""
from __future__ import annotations

import json
import os
from datetime import timedelta
from collections import defaultdict

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Avg, F
from django.http import JsonResponse, HttpResponseNotAllowed
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import ParkingSpace, ParkingHistory, CurrentFrame
from .bayesian_predictor import predict_remaining_minutes, invalidate_model_cache
from .recommender import recommend_with_explanation
from . import mock_camera


User = get_user_model()


# ==========================================================
#  유틸
# ==========================================================
def _serialize_space(sp, *, recommended_index=None):
    pred = None
    if sp.is_occupied and sp.plate_text and not sp.is_visitor:
        pred = predict_remaining_minutes(sp.plate_text, sp.entry_time)
    user_set_exit = _user_exit_time_for(sp.plate_text)
    return {
        'index': sp.index,
        'plate_text': sp.plate_text,
        'is_occupied': sp.is_occupied,
        'is_visitor': sp.is_visitor,
        'entry_time': sp.entry_time.isoformat() if sp.entry_time else None,
        'prediction': pred,
        'user_set_exit_time': user_set_exit,
        'is_recommended': (sp.index == recommended_index),
    }


def _user_exit_time_for(plate_text):
    if not plate_text:
        return None
    try:
        u = User.objects.get(car_number=plate_text)
    except User.DoesNotExist:
        return None
    weekday_name = timezone.localtime().strftime('%A')
    ts = u.timesets.filter(weekday=weekday_name).first()
    if ts and ts.exit_time:
        return ts.exit_time.strftime('%H:%M')
    return None


def _calc_weekday_stats():
    """요일별 평균 주차시간 / 점유차량 통계."""
    stats = {}
    weekdays_kr = ['월', '화', '수', '목', '금', '토', '일']
    for i in range(7):
        # Django의 week_day는 1=일요일,...,7=토요일
        django_wd = (i + 2) if i < 6 else 1
        hs = ParkingHistory.objects.filter(
            entry_time__week_day=django_wd,
            exit_time__isnull=False,
        )
        if not hs.exists():
            stats[weekdays_kr[i]] = {'avg_duration_min': 0, 'count': 0}
            continue
        durations = [(h.exit_time - h.entry_time).total_seconds() / 60.0 for h in hs]
        stats[weekdays_kr[i]] = {
            'avg_duration_min': round(sum(durations) / len(durations), 1),
            'count': len(durations),
        }
    return stats


# ==========================================================
#  통합 상태 API — 프론트가 폴링하는 메인 엔드포인트
# ==========================================================
@require_http_methods(['GET'])
def get_state(request):
    """프론트의 메인 상태 조회. 모든 정보 한방에 반환."""
    user = request.user
    user_plate = user.car_number if user.is_authenticated else None

    rec = recommend_with_explanation(user_plate)
    rec_idx = rec.get('recommended_index')

    spaces = [_serialize_space(sp, recommended_index=rec_idx)
              for sp in ParkingSpace.objects.all()]

    occupied = [s for s in spaces if s['is_occupied']]
    visitor = [s for s in spaces if s['is_visitor']]
    empty = [s for s in spaces if not s['is_occupied']]

    cf = CurrentFrame.get_latest()
    current_frame = None
    if cf:
        current_frame = {
            'image_url': cf.image_path,
            'captured_at': cf.captured_at.isoformat(),
            'note': cf.note,
        }

    return JsonResponse({
        'ok': True,
        'now': timezone.now().isoformat(),
        'user': {
            'authenticated': user.is_authenticated,
            'username': user.username if user.is_authenticated else None,
            'car_number': user_plate,
        },
        'spaces': spaces,
        'summary': {
            'total': len(spaces),
            'occupied': len(occupied),
            'visitor': len(visitor),
            'empty': len(empty),
        },
        'recommendation': rec,
        'current_frame': current_frame,
        'demo': mock_camera.current_step_info(),
        'weekday_stats': _calc_weekday_stats(),
    })


@require_http_methods(['GET'])
def get_current_frame(request):
    cf = CurrentFrame.get_latest()
    if not cf:
        return JsonResponse({'ok': False, 'error': 'no_frame'}, status=404)
    return JsonResponse({
        'ok': True,
        'image_url': cf.image_path,
        'captured_at': cf.captured_at.isoformat(),
        'note': cf.note,
    })


# ==========================================================
#  데모 컨트롤 API (수동 시연용)
# ==========================================================
@csrf_exempt
@require_http_methods(['POST'])
def demo_step(request):
    """프론트의 '다음 시나리오' / '이전' 버튼."""
    payload = json.loads(request.body or '{}')
    forward = payload.get('forward', True)
    info = mock_camera.step_once(forward=forward)
    return JsonResponse({'ok': True, 'demo': info})


@csrf_exempt
@require_http_methods(['POST'])
def demo_reset(request):
    info = mock_camera.reset_demo()
    return JsonResponse({'ok': True, 'demo': info})


@csrf_exempt
@require_http_methods(['POST'])
def demo_set_mode(request):
    payload = json.loads(request.body or '{}')
    mode = payload.get('mode', 'AUTO').upper()
    new_mode = mock_camera.set_mode(mode)
    return JsonResponse({'ok': True, 'mode': new_mode})


# ==========================================================
#  레거시 호환 API
#  외부 카메라 클라이언트 코드가 다시 살아나도 동작하도록 보존
# ==========================================================
@csrf_exempt
def update_parking_data(request):
    """
    [원본 호환] 외부 카메라 클라이언트의 POST를 받아 DB 갱신.
    DEMO_MODE에서는 mock_camera가 주체이므로 무시되지만 엔드포인트는 살아있음.

    원본 형태:
      data = {'plates': [{'plate_text': '52다 3682', 'index': 3}, ...],
              'free':   [{'free': 2}, ...]}
    """
    if request.method != 'POST':
        return HttpResponseNotAllowed(['POST'])

    if getattr(settings, 'DEMO_MODE', False):
        return JsonResponse({
            'ok': True,
            'note': 'DEMO_MODE active — payload accepted but ignored.',
        })

    raw = request.POST.get('json_data')
    if not raw:
        try:
            data = json.loads(request.body or '{}')
        except json.JSONDecodeError:
            return JsonResponse({'ok': False, 'error': 'invalid_json'}, status=400)
    else:
        data = json.loads(raw)

    now = timezone.now()
    spaces = {sp.index: sp for sp in ParkingSpace.objects.all()}

    for plate in data.get('plates', []):
        idx = plate.get('index')
        ptext = plate.get('plate_text')
        if idx not in spaces:
            continue
        sp = spaces[idx]
        if (not sp.is_occupied) or sp.plate_text != ptext:
            sp.plate_text = ptext
            sp.is_occupied = True
            sp.is_visitor = (ptext == '외부차량')
            sp.entry_time = now
            sp.exit_time = None
            sp.save()
            ParkingHistory.objects.create(
                plate_text=ptext, index=idx, entry_time=now, exit_time=None
            )
            invalidate_model_cache(ptext)

    for free in data.get('free', []):
        idx = free.get('free')
        if idx not in spaces:
            continue
        sp = spaces[idx]
        if sp.is_occupied:
            old_plate = sp.plate_text
            sp.exit_time = now
            sp.is_occupied = False
            sp.plate_text = None
            sp.is_visitor = False
            sp.save()
            last_h = ParkingHistory.objects.filter(
                plate_text=old_plate, index=idx, exit_time__isnull=True
            ).last()
            if last_h:
                last_h.exit_time = now
                last_h.save()
            invalidate_model_cache(old_plate)

    if 'image' in request.FILES:
        img = request.FILES['image']
        out_dir = os.path.join(settings.BASE_DIR, 'parking_status', 'img')
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(
            out_dir, f"image_{now.strftime('%Y%m%d_%H%M%S')}.png")
        with open(out_path, 'wb') as f:
            for chunk in img.chunks():
                f.write(chunk)

    return JsonResponse({'ok': True})


@require_http_methods(['GET'])
def get_parking_data_legacy(request):
    """[원본 호환] 기존 프론트 템플릿이 호출하던 형태."""
    parking = list(ParkingSpace.objects.all().values())
    history = list(ParkingHistory.objects.all().values()[:200])
    return JsonResponse({
        'parking': parking,
        'history': history,
        'image_url': (CurrentFrame.get_latest().image_path
                      if CurrentFrame.get_latest() else None),
    })
