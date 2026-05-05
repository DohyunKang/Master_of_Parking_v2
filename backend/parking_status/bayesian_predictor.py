"""
============================================================
 Bayesian Exit-Time Predictor
============================================================
 [why this module]
 원본 프로젝트는 강화학습(RL) 기반 출차 예측을 채택했으나,
 빌라 단위 데이터셋(차량 6대 × 4주 ≈ 168 episode)은
 RL 정책이 수렴하기엔 episode 수가 부족함이 실험에서 확인됨.

 → 작은 데이터에 강하고, '예측의 불확실성(=신뢰구간)'을
   네이티브로 제공하는 Gaussian Process Regression(GPR)로 전환.

 입력 feature: [요일(0~6), 입차 시각(분 단위 0~1439)]
 출력: 예상 주차 지속시간(분) + 표준편차

 신뢰구간을 UI에서 "약 187분 ± 32분" 같이 정직하게 표시 가능.

------------------------------------------------------------
 [참고: 원본의 강화학습 의사코드 — 데이터 충분 시 복원 가능]
------------------------------------------------------------
 # state  s = (요일, 시각, 점유율, 차량ID)
 # action a = 출차 임박 클래스 {0:soon, 1:later, 2:much_later}
 # reward r = -|예측 - 실제| / 60  (시간 오차에 비례한 음의 보상)
 #
 # for episode in range(N):
 #     s = env.reset()
 #     while not done:
 #         a = epsilon_greedy(Q[s])
 #         s', r, done = env.step(a)
 #         Q[s][a] += alpha * (r + gamma * max(Q[s']) - Q[s][a])
 #
 # → episode가 충분치 않아 Q-table 수렴 실패. GPR로 대체.
============================================================
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Optional, Tuple

import numpy as np
from django.utils import timezone

from .models import ParkingHistory


# 모델 핸들 캐시 (앱 라이프사이클 동안 재사용)
_model_cache: dict[str, dict] = {}


def _features_from_entry(entry_time) -> np.ndarray:
    """[요일, 분단위시각]을 [-1,1] 근방으로 정규화."""
    weekday = entry_time.weekday()  # 0~6
    minutes = entry_time.hour * 60 + entry_time.minute  # 0~1439
    # 요일과 시각을 sin/cos 인코딩하면 cyclical 특성을 잘 표현
    wd_sin = math.sin(2 * math.pi * weekday / 7)
    wd_cos = math.cos(2 * math.pi * weekday / 7)
    t_sin = math.sin(2 * math.pi * minutes / 1440)
    t_cos = math.cos(2 * math.pi * minutes / 1440)
    return np.array([wd_sin, wd_cos, t_sin, t_cos], dtype=float)


def _build_dataset(plate_text: str) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
    histories = ParkingHistory.objects.filter(
        plate_text=plate_text,
        exit_time__isnull=False,
    ).order_by('entry_time')

    X, y = [], []
    for h in histories:
        if not h.exit_time or not h.entry_time:
            continue
        duration_min = (h.exit_time - h.entry_time).total_seconds() / 60.0
        if duration_min <= 0 or duration_min > 24 * 60:
            continue  # 이상치 컷
        X.append(_features_from_entry(h.entry_time))
        y.append(duration_min)

    if len(X) < 3:
        return None, None
    return np.asarray(X), np.asarray(y)


def _train_gp(plate_text: str):
    """차량별 GP 모델을 학습하고 캐시."""
    try:
        from sklearn.gaussian_process import GaussianProcessRegressor
        from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel
    except ImportError:
        return None

    X, y = _build_dataset(plate_text)
    if X is None:
        return None

    kernel = ConstantKernel(1.0) * RBF(length_scale=1.0) + WhiteKernel(noise_level=10.0)
    gp = GaussianProcessRegressor(
        kernel=kernel,
        alpha=1e-3,
        normalize_y=True,
        n_restarts_optimizer=2,
        random_state=42,
    )
    gp.fit(X, y)

    _model_cache[plate_text] = {
        'model': gp,
        'n': len(X),
        'mean': float(np.mean(y)),
        'std': float(np.std(y)) if len(y) > 1 else 30.0,
    }
    return _model_cache[plate_text]


def predict_remaining_minutes(plate_text: str, entry_time) -> dict:
    """
    어떤 차량이 entry_time에 입차했을 때 '앞으로 몇 분 더 있을지' 예측.

    return {
        'predicted_duration_min': float,    # 총 주차시간 예측
        'remaining_min': float,             # 지금부터 남은 시간
        'std_min': float,                   # 표준편차
        'confidence': 'low' | 'mid' | 'high',
        'estimated_exit_time': iso str | None,
        'method': 'gp' | 'fallback_mean' | 'fallback_default',
        'sample_size': int,
    }
    """
    cache = _model_cache.get(plate_text) or _train_gp(plate_text)

    if cache is None:
        # 학습 데이터 부족 → 전역 통계 기반 폴백
        all_durs = []
        for h in ParkingHistory.objects.filter(exit_time__isnull=False)[:200]:
            d = (h.exit_time - h.entry_time).total_seconds() / 60.0
            if 0 < d < 24 * 60:
                all_durs.append(d)
        if all_durs:
            mean = float(np.mean(all_durs))
            std = float(np.std(all_durs)) or 30.0
            method = 'fallback_mean'
            n = len(all_durs)
        else:
            mean, std, method, n = 240.0, 60.0, 'fallback_default', 0
        predicted_total = mean
        std_minutes = std
    else:
        gp = cache['model']
        feat = _features_from_entry(entry_time).reshape(1, -1)
        mu, sigma = gp.predict(feat, return_std=True)
        predicted_total = float(mu[0])
        std_minutes = float(sigma[0])
        method = 'gp'
        n = cache['n']

    elapsed = (timezone.now() - entry_time).total_seconds() / 60.0
    remaining = max(0.0, predicted_total - elapsed)

    # 신뢰도 등급화
    if std_minutes < 25 and n >= 10:
        confidence = 'high'
    elif std_minutes < 60:
        confidence = 'mid'
    else:
        confidence = 'low'

    estimated_exit = entry_time + timedelta(minutes=predicted_total)

    return {
        'predicted_duration_min': round(predicted_total, 1),
        'remaining_min': round(remaining, 1),
        'std_min': round(std_minutes, 1),
        'confidence': confidence,
        'estimated_exit_time': estimated_exit.isoformat() if estimated_exit else None,
        'method': method,
        'sample_size': n,
    }


def invalidate_model_cache(plate_text: Optional[str] = None):
    """이력이 추가/수정되면 호출 → 다음 예측 때 재학습."""
    if plate_text is None:
        _model_cache.clear()
    else:
        _model_cache.pop(plate_text, None)
