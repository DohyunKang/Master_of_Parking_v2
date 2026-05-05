"""
============================================================
 Multi-Layer Parking Spot Recommender
============================================================
 [why]
 원본의 추천 로직은 '차량별 과거 빈도 + 임의 가중치'만 사용.
 결과적으로 모든 사용자에게 항상 '오른쪽 위 → 옆자리' 같은
 비슷한 패턴으로만 추천됨.

 본 모듈은 4개 layer의 점수를 가중합해 다양성과 설명가능성을 확보.

  1) Spatial Value     : 주차장 구조 자체의 가치 (입구 거리, 코너성)
  2) Personal Pattern  : 차량별 과거 선호 (시간 감쇠 적용)
  3) Neighbor Exit     : 옆자리 차량의 출차 임박도 (베이지안 예측 활용)
  4) Blocking Risk     : 통로 차단/이중주차 위험 (음의 가중치)

  final = w1*S + w2*P + w3*N - w4*B

 각 layer 점수는 0~100으로 정규화되어 UI에 그대로 시각화 가능.
============================================================
"""
from __future__ import annotations

import math
from datetime import datetime
from typing import List, Optional

from django.utils import timezone

from .models import ParkingSpace, ParkingHistory
from .bayesian_predictor import predict_remaining_minutes


# ==========================================================
#  주차장 레이아웃 (하드코딩) — 원본 시연영상의 6칸 구조 그대로
# ==========================================================
#  ⇩ 입구 (위쪽)
#   ┌────┬────┬────┐
#   │ 1  │ 2  │ 3  │   row=0 (상단)
#   ├────┼────┼────┤
#   │ 4  │ 5  │ 6  │   row=1 (하단, 출입 불가 벽)
#   └────┴────┴────┘
#
#  좌표(grid): (row, col)
LAYOUT = {
    1: {'row': 0, 'col': 0},
    2: {'row': 0, 'col': 1},
    3: {'row': 0, 'col': 2},
    4: {'row': 1, 'col': 0},
    5: {'row': 1, 'col': 1},
    6: {'row': 1, 'col': 2},
}
ENTRY_POSITION = (-0.5, 1.0)  # 입구 가상 좌표 (상단 중앙)


def _spatial_value(idx: int) -> float:
    """입구 거리 + 코너성 + 가시성. 0~100."""
    pos = LAYOUT.get(idx)
    if not pos:
        return 0.0
    # 1) 입구 가까울수록 +
    dy = pos['row'] - ENTRY_POSITION[0]
    dx = pos['col'] - ENTRY_POSITION[1]
    distance = math.hypot(dy, dx)
    proximity_score = max(0.0, 100.0 - distance * 35.0)

    # 2) 코너 자리는 출차 용이 → 보너스
    corner_bonus = 8.0 if pos['col'] in (0, 2) else 0.0

    # 3) 상단열은 입구 직접 면 → 시야 좋음
    front_bonus = 6.0 if pos['row'] == 0 else 0.0

    return min(100.0, proximity_score + corner_bonus + front_bonus)


def _personal_pattern(plate_text: str, idx: int, now=None) -> float:
    """
    차량의 과거 이력 중 idx 자리에 주차한 빈도를
    '최근일수록 가중'하는 지수감쇠로 점수화. 0~100.
    """
    if not plate_text:
        return 0.0
    now = now or timezone.now()
    histories = ParkingHistory.objects.filter(plate_text=plate_text)
    if not histories.exists():
        return 0.0

    half_life_days = 14.0  # 14일 지나면 가중치 절반
    weighted_match = 0.0
    weighted_total = 0.0
    same_weekday = now.weekday()
    same_hour = now.hour

    for h in histories:
        days_ago = max(0.0, (now - h.entry_time).total_seconds() / 86400.0)
        w = 0.5 ** (days_ago / half_life_days)

        # 같은 요일/시간대에 댄 이력은 추가 가중
        ctx = 1.0
        if h.entry_time.weekday() == same_weekday:
            ctx += 0.4
        if abs(h.entry_time.hour - same_hour) <= 2:
            ctx += 0.3
        w_ctx = w * ctx

        weighted_total += w_ctx
        if h.index == idx:
            weighted_match += w_ctx

    if weighted_total == 0:
        return 0.0
    ratio = weighted_match / weighted_total  # 0~1
    # 단일 자리에 100% 몰려도 100점, 균등이면 ~16점(=1/6)
    return round(ratio * 100, 1)


def _neighbor_exit_imminence(idx: int) -> tuple[float, list]:
    """
    인접한 자리의 차량이 곧 출차하면, 그 자리는 출입이 더 쉬워짐.
    인접 차량의 '남은 분'이 작을수록 점수↑. 0~100.
    """
    pos = LAYOUT.get(idx)
    if not pos:
        return 0.0, []
    # 같은 행/열에서 col 차이 1, 또는 row 차이 1인 자리들을 인접으로 봄
    neighbors = []
    for n_idx, npos in LAYOUT.items():
        if n_idx == idx:
            continue
        dr = abs(npos['row'] - pos['row'])
        dc = abs(npos['col'] - pos['col'])
        if (dr + dc) == 1:
            neighbors.append(n_idx)

    if not neighbors:
        return 0.0, []

    info_list = []
    contributions = []
    for n_idx in neighbors:
        try:
            sp = ParkingSpace.objects.get(index=n_idx)
        except ParkingSpace.DoesNotExist:
            continue
        if not sp.is_occupied or not sp.entry_time or sp.is_visitor:
            # 빈자리/외부차량은 도움이 되지 않거나 정보 없음
            continue
        pred = predict_remaining_minutes(sp.plate_text, sp.entry_time)
        rem = pred['remaining_min']
        # 30분 이내 출차 예상 → 거의 만점, 4시간 이상 → 0점
        score = max(0.0, 100.0 - rem * 0.4)
        contributions.append(score)
        info_list.append({
            'neighbor_index': n_idx,
            'plate_text': sp.plate_text,
            'remaining_min': rem,
            'confidence': pred['confidence'],
        })

    if not contributions:
        return 0.0, info_list
    return round(sum(contributions) / len(contributions), 1), info_list


def _blocking_risk(idx: int) -> float:
    """
    통로를 막거나 다른 차량 출입을 방해하기 쉬운 자리에 양의 위험도.
    0~100 (높을수록 위험). 최종 합산에서 -w4*B로 차감됨.
    """
    pos = LAYOUT.get(idx)
    if not pos:
        return 0.0
    # 가운데 위치는 양옆 차량과의 충돌 가능성↑
    center_penalty = 25.0 if pos['col'] == 1 else 5.0
    # 안쪽 행(row 1)은 회차 어려움
    inner_penalty = 15.0 if pos['row'] == 1 else 0.0
    return min(100.0, center_penalty + inner_penalty)


# ==========================================================
#  최종 가중치
#   - 사용자 피드백 누적되면 베이지안 최적화로 튜닝 가능
#   - 현재는 합리적 초기값
# ==========================================================
WEIGHTS = {
    'spatial': 0.30,
    'personal': 0.40,
    'neighbor': 0.20,
    'blocking': 0.30,  # 차감되는 항
}


def recommend_with_explanation(plate_text: Optional[str]) -> dict:
    """
    빈자리 중 최고 점수 자리를 추천하고, 모든 후보의
    layer-by-layer 점수표(=설명가능성)를 함께 반환.
    """
    spaces = list(ParkingSpace.objects.all())
    candidates = []
    now = timezone.now()

    for sp in spaces:
        if sp.is_occupied:
            continue
        s_val = _spatial_value(sp.index)
        p_val = _personal_pattern(plate_text, sp.index, now=now)
        n_val, n_detail = _neighbor_exit_imminence(sp.index)
        b_val = _blocking_risk(sp.index)

        final = (
            WEIGHTS['spatial'] * s_val
            + WEIGHTS['personal'] * p_val
            + WEIGHTS['neighbor'] * n_val
            - WEIGHTS['blocking'] * b_val
        )

        candidates.append({
            'index': sp.index,
            'final_score': round(final, 1),
            'breakdown': {
                'spatial': round(s_val, 1),
                'personal': round(p_val, 1),
                'neighbor': round(n_val, 1),
                'blocking': round(b_val, 1),
            },
            'neighbors': n_detail,
        })

    if not candidates:
        return {'recommended_index': None, 'candidates': []}

    candidates.sort(key=lambda c: c['final_score'], reverse=True)
    return {
        'recommended_index': candidates[0]['index'],
        'candidates': candidates,
        'weights': WEIGHTS,
    }
