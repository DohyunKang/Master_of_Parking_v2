"""
============================================================
 Mock Camera v2 — JSON-driven Simulation Engine
============================================================
 [how it works]
 preprocess_frames.py 가 YOLO+EasyOCR로 691장을 사전 분석하여
 demo_assets/frame_results/*.json 을 생성.

 이 모듈은 그 JSON을 시간순으로 읽으며 ParkingSpace DB를 갱신.
 즉 이미지 속 실제 차량 배치 = 프론트 그리드 상태가 정확히 일치.

 JSON이 아직 없으면 (preprocess 안 돌렸으면) 기존 하드코딩
 시나리오로 폴백하여 앱 자체는 정상 가동.

 [동작 모드]
   AUTO   : 일정 주기로 다음 프레임으로 자동 진행
   MANUAL : 프론트에서 step API를 호출했을 때만 진행

 [원본 카메라 연결 코드 - 주석으로 보존]
 운영 환경에선 아래 형태였음:

     # import cv2
     # cap = cv2.VideoCapture(0)         # USB 카메라
     # while cap.isOpened():
     #     ok, frame = cap.read()
     #     if not ok: continue
     #     gray = enhance_grayscale(frame)
     #     plates = yolo_detect_and_ocr(gray)        # YOLOv8 + EasyOCR
     #     payload = build_payload(plates)
     #     requests.post(API_URL + 'update_parking_data/', json=payload)
     #     time.sleep(3)

 본 데모는 이 사이클을 'frames + JSON 결과'로 재현.
============================================================
"""
from __future__ import annotations

import json
import logging
import os
import threading
import time
from typing import List, Optional

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


# ==========================================================
#  하드코딩 폴백 시나리오 (JSON 없을 때 사용)
# ==========================================================
PLATE_LIST = ["52da 3682", "23ma 3562", "35u 9235",
              "68o 8269", "33ra 6538", "56ga 9683"]

FALLBACK_SCENARIOS = [
    {'desc': 'Parking lot empty',
     'spaces': [(i, None, False) for i in range(1, 7)]},
    {'desc': '56ga 9683 enters spot 2',
     'spaces': [(1, None, False), (2, '56ga 9683', True), (3, None, False),
                (4, None, False), (5, None, False), (6, None, False)]},
    {'desc': '52da 3682 enters spot 4',
     'spaces': [(1, None, False), (2, '56ga 9683', True), (3, None, False),
                (4, '52da 3682', True), (5, None, False), (6, None, False)]},
    {'desc': 'Multiple entries',
     'spaces': [(1, None, False), (2, '56ga 9683', True), (3, None, False),
                (4, '52da 3682', True), (5, '23ma 3562', True), (6, '33ra 6538', True)]},
    {'desc': '68o 8269 enters - nearly full',
     'spaces': [(1, '68o 8269', True), (2, '56ga 9683', True), (3, None, False),
                (4, '52da 3682', True), (5, '23ma 3562', True), (6, '33ra 6538', True)]},
    {'desc': '56ga 9683 exits',
     'spaces': [(1, '68o 8269', True), (2, None, False), (3, None, False),
                (4, '52da 3682', True), (5, '23ma 3562', True), (6, '33ra 6538', True)]},
    {'desc': '52da 3682 exits',
     'spaces': [(1, '68o 8269', True), (2, None, False), (3, None, False),
                (4, None, False), (5, '23ma 3562', True), (6, '33ra 6538', True)]},
]


# ==========================================================
#  내부 상태 (스레드 안전)
# ==========================================================
_state_lock = threading.RLock()
_runtime = {
    'step_index': 0,
    'frame_files': [],       # 정렬된 PNG 파일명 리스트
    'json_files': [],        # 정렬된 JSON 파일명 리스트 (frame_results/)
    'use_json': False,       # JSON 모드 활성 여부
    'mode': 'AUTO',          # 'AUTO' | 'MANUAL'
    'thread_started': False,
}


def _list_frames() -> List[str]:
    d = settings.DEMO_FRAMES_DIR
    if not os.path.isdir(d):
        return []
    files = [f for f in os.listdir(d) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    files.sort()
    return files


def _list_json_results() -> List[str]:
    d = settings.DEMO_FRAMES_DIR.parent / 'frame_results'
    if not os.path.isdir(d):
        return []
    files = [f for f in os.listdir(d) if f.endswith('.json')]
    files.sort()
    return files


def _load_json_result(json_filename: str) -> Optional[dict]:
    d = settings.DEMO_FRAMES_DIR.parent / 'frame_results'
    path = d / json_filename
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.warning("Failed to load %s: %s", path, e)
        return None


def _apply_json_step(step_idx: int):
    """JSON 분석 결과를 기반으로 ParkingSpace 테이블 갱신."""
    from .models import ParkingSpace, ParkingHistory, CurrentFrame
    from .bayesian_predictor import invalidate_model_cache

    json_files = _runtime['json_files']
    if not json_files:
        return

    jf = json_files[step_idx % len(json_files)]
    data = _load_json_result(jf)
    if data is None:
        return

    now = timezone.now()

    # 현재 occupied 정보
    occupied_map = {}  # index -> plate_text
    for occ in data.get('occupied', []):
        idx = occ.get('index')
        plate = occ.get('plate_text', '').strip()
        if idx and 1 <= idx <= 6:
            occupied_map[idx] = plate

    empty_set = set(data.get('empty', []))

    for idx in range(1, 7):
        space, _ = ParkingSpace.objects.get_or_create(index=idx)

        if idx in occupied_map:
            plate = occupied_map[idx]
            is_new = (not space.is_occupied) or (space.plate_text != plate)

            if is_new:
                # 이전 차량 출차 처리
                if space.is_occupied and space.plate_text:
                    last_h = ParkingHistory.objects.filter(
                        plate_text=space.plate_text,
                        index=idx,
                        exit_time__isnull=True,
                    ).order_by('-entry_time').first()
                    if last_h:
                        last_h.exit_time = now
                        last_h.save()
                        invalidate_model_cache(space.plate_text)

                space.plate_text = plate or f'vehicle_{idx}'
                space.is_occupied = True
                space.is_visitor = not plate  # OCR 실패 시 외부차량 취급
                space.entry_time = now
                space.exit_time = None
                space.save()

                if plate:
                    ParkingHistory.objects.create(
                        plate_text=plate, index=idx,
                        entry_time=now, exit_time=None,
                    )
        elif idx in empty_set or idx not in occupied_map:
            if space.is_occupied:
                if space.plate_text:
                    last_h = ParkingHistory.objects.filter(
                        plate_text=space.plate_text,
                        index=idx,
                        exit_time__isnull=True,
                    ).order_by('-entry_time').first()
                    if last_h:
                        last_h.exit_time = now
                        last_h.save()
                        invalidate_model_cache(space.plate_text)

                space.plate_text = None
                space.is_occupied = False
                space.is_visitor = False
                space.entry_time = None
                space.exit_time = now
                space.save()

    # 현재 프레임 갱신
    frame_name = data.get('frame', '')
    frame_files = _runtime['frame_files']
    if frame_name and frame_name in frame_files:
        path = f"/frames/{frame_name}"
    elif frame_files:
        fi = step_idx % len(frame_files)
        path = f"/frames/{frame_files[fi]}"
    else:
        path = ''

    desc_parts = []
    for occ in data.get('occupied', []):
        if occ.get('plate_text'):
            desc_parts.append(f"#{occ['index']}:{occ['plate_text']}")
    desc = ', '.join(desc_parts) if desc_parts else 'empty'

    CurrentFrame.objects.create(
        image_path=path,
        captured_at=now,
        note=f"YOLO: {desc}",
    )
    # 오래된 CurrentFrame 정리
    ids_to_keep = list(CurrentFrame.objects.order_by('-id')
                       .values_list('id', flat=True)[:30])
    CurrentFrame.objects.exclude(id__in=ids_to_keep).delete()


def _apply_fallback_step(step_idx: int):
    """JSON 없을 때 하드코딩 시나리오 사용."""
    from .models import ParkingSpace, ParkingHistory, CurrentFrame
    from .bayesian_predictor import invalidate_model_cache

    step = FALLBACK_SCENARIOS[step_idx % len(FALLBACK_SCENARIOS)]
    now = timezone.now()

    for idx, plate, is_occupied in step['spaces']:
        space, _ = ParkingSpace.objects.get_or_create(index=idx)

        if is_occupied:
            if not space.is_occupied or space.plate_text != plate:
                if space.is_occupied and space.plate_text:
                    last_h = ParkingHistory.objects.filter(
                        plate_text=space.plate_text, index=idx,
                        exit_time__isnull=True,
                    ).order_by('-entry_time').first()
                    if last_h:
                        last_h.exit_time = now
                        last_h.save()
                        invalidate_model_cache(space.plate_text)

                space.plate_text = plate
                space.is_occupied = True
                space.is_visitor = False
                space.entry_time = now
                space.exit_time = None
                space.save()

                if plate:
                    ParkingHistory.objects.create(
                        plate_text=plate, index=idx,
                        entry_time=now, exit_time=None,
                    )
        else:
            if space.is_occupied:
                if space.plate_text:
                    last_h = ParkingHistory.objects.filter(
                        plate_text=space.plate_text, index=idx,
                        exit_time__isnull=True,
                    ).order_by('-entry_time').first()
                    if last_h:
                        last_h.exit_time = now
                        last_h.save()
                        invalidate_model_cache(space.plate_text)

                space.plate_text = None
                space.is_occupied = False
                space.is_visitor = False
                space.entry_time = None
                space.exit_time = now
                space.save()

    # 프레임 갱신
    frame_files = _runtime['frame_files']
    if frame_files:
        fi = step_idx % len(frame_files)
        path = f"/frames/{frame_files[fi]}"
        CurrentFrame.objects.create(image_path=path, captured_at=now,
                                    note=step['desc'])
        ids_to_keep = list(CurrentFrame.objects.order_by('-id')
                           .values_list('id', flat=True)[:30])
        CurrentFrame.objects.exclude(id__in=ids_to_keep).delete()


def _apply_step(step_idx: int):
    if _runtime['use_json']:
        _apply_json_step(step_idx)
    else:
        _apply_fallback_step(step_idx)


# ==========================================================
#  Public API
# ==========================================================
def step_once(forward: bool = True):
    with _state_lock:
        total = _total_steps()
        delta = 1 if forward else -1
        _runtime['step_index'] = (_runtime['step_index'] + delta) % total
        _apply_step(_runtime['step_index'])
        return current_step_info()


def reset_demo():
    from .models import ParkingSpace, ParkingHistory, CurrentFrame
    with _state_lock:
        _runtime['step_index'] = 0
        ParkingSpace.objects.all().delete()
        CurrentFrame.objects.all().delete()
        for i in range(1, 7):
            ParkingSpace.objects.create(index=i, is_occupied=False)
        _apply_step(0)
        return current_step_info()


def set_mode(mode: str):
    with _state_lock:
        if mode in ('AUTO', 'MANUAL'):
            _runtime['mode'] = mode
        return _runtime['mode']


def _total_steps():
    if _runtime['use_json']:
        return max(1, len(_runtime['json_files']))
    return len(FALLBACK_SCENARIOS)


def current_step_info():
    total = _total_steps()
    idx = _runtime['step_index'] % total

    if _runtime['use_json'] and _runtime['json_files']:
        jf = _runtime['json_files'][idx]
        data = _load_json_result(jf)
        desc = f"Frame: {jf}"
        if data:
            n_cars = data.get('raw_counts', {}).get('cars', 0)
            n_empty = len(data.get('empty', []))
            desc = f"YOLO: {n_cars} cars, {n_empty} empty"
    else:
        step = FALLBACK_SCENARIOS[idx % len(FALLBACK_SCENARIOS)]
        desc = step['desc']

    return {
        'mode': _runtime['mode'],
        'step_index': idx,
        'total_steps': total,
        'description': desc,
        'source': 'yolo_json' if _runtime['use_json'] else 'fallback_scenario',
    }


def _auto_loop():
    interval = getattr(settings, 'DEMO_FRAME_INTERVAL_SECONDS', 3)
    while True:
        try:
            with _state_lock:
                if _runtime['mode'] == 'AUTO':
                    total = _total_steps()
                    _runtime['step_index'] = (_runtime['step_index'] + 1) % total
                    _apply_step(_runtime['step_index'])
        except Exception as e:
            logger.exception("mock_camera auto loop error: %s", e)
        time.sleep(interval)


def start_mock_camera_thread():
    with _state_lock:
        if _runtime['thread_started']:
            return

        _runtime['frame_files'] = _list_frames()
        _runtime['json_files'] = _list_json_results()
        _runtime['use_json'] = len(_runtime['json_files']) > 0

        if _runtime['use_json']:
            logger.info("Mock camera: JSON mode (%d frames analyzed)",
                        len(_runtime['json_files']))
        else:
            logger.info("Mock camera: Fallback scenario mode (run preprocess_frames.py for YOLO analysis)")

        try:
            from .models import ParkingSpace
            if not ParkingSpace.objects.exists():
                for i in range(1, 7):
                    ParkingSpace.objects.create(index=i, is_occupied=False)
            _apply_step(_runtime['step_index'])
        except Exception as e:
            logger.warning("init bootstrap skipped: %s", e)

        t = threading.Thread(target=_auto_loop, name='mock_camera', daemon=True)
        t.start()
        _runtime['thread_started'] = True
        logger.info("Mock camera thread started (interval=%ss)",
                    settings.DEMO_FRAME_INTERVAL_SECONDS)
