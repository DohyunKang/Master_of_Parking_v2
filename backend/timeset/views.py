import json

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import TimeSet


def _serialize(ts):
    return {
        'weekday': ts.weekday,
        'exit_time': ts.exit_time.strftime('%H:%M') if ts.exit_time else None,
    }


@require_http_methods(['GET'])
def list_my_timeset(request):
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'error': 'unauthenticated'}, status=401)
    items = [_serialize(t) for t in request.user.timesets.all()]
    return JsonResponse({'ok': True, 'items': items})


@csrf_exempt
@require_http_methods(['POST'])
def upsert_timeset(request):
    """POST { weekday: 'Monday', exit_time: '18:30' or null }"""
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'error': 'unauthenticated'}, status=401)
    payload = json.loads(request.body or '{}')
    weekday = payload.get('weekday')
    exit_time = payload.get('exit_time')

    if not weekday:
        return JsonResponse({'ok': False, 'error': 'weekday_required'}, status=400)

    ts, _ = TimeSet.objects.get_or_create(user=request.user, weekday=weekday)
    if exit_time:
        try:
            hh, mm = exit_time.split(':')
            ts.exit_time = timezone.datetime.strptime(f'{hh}:{mm}', '%H:%M').time()
        except Exception:
            return JsonResponse({'ok': False, 'error': 'invalid_time'}, status=400)
    else:
        ts.exit_time = None
    ts.save()
    return JsonResponse({'ok': True, 'item': _serialize(ts)})
