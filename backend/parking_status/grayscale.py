"""
============================================================
 Image Preprocessing — Grayscale Enhancement
============================================================
 [why]
 원본은 cv2.cvtColor(BGR2GRAY) 단순 변환만 사용해
 모델하우스 조명 변화(낮/밤, 그림자)에 취약.

 본 모듈은 다음 파이프라인으로 강건성을 향상:
   1) BGR → Grayscale
   2) Bilateral filter  : 노이즈 제거 + 엣지 보존
   3) CLAHE             : 국소 대비 향상 (조명 불균일 보정)
   4) Sharpen kernel    : 번호판 글자 가독성↑ (OCR 보조)

 (선택) ParkingSpace ROI 마스킹 → 전체 프레임을
 6칸 + 입출구 영역으로만 한정해 처리 비용 절감.

 외부 카메라 클라이언트(YOLOv8 + EasyOCR) 측에서 import해 사용하던
 함수. 데모 모드에선 호출 경로가 제한적이지만, 코드 자산으로 보존.
============================================================
"""
from __future__ import annotations

from typing import Optional


# ROI 좌표(정규화). 외부 카메라 캘리브레이션 시 채워두는 형태.
# 실제 운영 카메라가 다시 설치되면 여기 좌표만 갱신해도 됨.
SPACE_ROI_NORMALIZED = {
    1: {'x1': 0.05, 'y1': 0.20, 'x2': 0.32, 'y2': 0.50},
    2: {'x1': 0.34, 'y1': 0.20, 'x2': 0.62, 'y2': 0.50},
    3: {'x1': 0.64, 'y1': 0.20, 'x2': 0.95, 'y2': 0.50},
    4: {'x1': 0.05, 'y1': 0.55, 'x2': 0.32, 'y2': 0.85},
    5: {'x1': 0.34, 'y1': 0.55, 'x2': 0.62, 'y2': 0.85},
    6: {'x1': 0.64, 'y1': 0.55, 'x2': 0.95, 'y2': 0.85},
}


def enhance_grayscale(bgr_image, *, use_clahe: bool = True,
                      sharpen: bool = True):
    """
    Args:
        bgr_image: numpy ndarray (H,W,3) — OpenCV BGR
    Returns:
        numpy ndarray (H,W) — 보정된 grayscale
        실패 시 None.
    """
    try:
        import cv2
        import numpy as np
    except ImportError:
        return None

    if bgr_image is None:
        return None

    gray = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2GRAY)

    # 1) Bilateral filter: 엣지 보존하며 잡음 제거
    gray = cv2.bilateralFilter(gray, d=5, sigmaColor=50, sigmaSpace=50)

    # 2) CLAHE: 국소 영역별 히스토그램 평활화 → 조명 불균일에 강함
    if use_clahe:
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        gray = clahe.apply(gray)

    # 3) Sharpen: 번호판 글자 외곽선 부각 → OCR 정확도↑
    if sharpen:
        kernel = np.array([[0, -1, 0],
                           [-1, 5, -1],
                           [0, -1, 0]])
        gray = cv2.filter2D(gray, -1, kernel)

    return gray


def crop_space_roi(image, space_index: int):
    """주차면 ROI만 잘라서 반환 (없거나 cv2 미설치 시 None)."""
    try:
        import numpy as np  # noqa: F401
    except ImportError:
        return None
    roi = SPACE_ROI_NORMALIZED.get(space_index)
    if image is None or roi is None:
        return None
    h, w = image.shape[:2]
    x1, y1 = int(roi['x1'] * w), int(roi['y1'] * h)
    x2, y2 = int(roi['x2'] * w), int(roi['y2'] * h)
    return image[y1:y2, x1:x2]


# ----------------------------------------------------------
# [원본 코드 보존: 단순 변환]
# def to_gray_simple(bgr_image):
#     import cv2
#     return cv2.cvtColor(bgr_image, cv2.COLOR_BGR2GRAY)
# ----------------------------------------------------------
