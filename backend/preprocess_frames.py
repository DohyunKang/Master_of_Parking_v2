"""
============================================================
 preprocess_frames.py v5 - Hybrid DB + Hardcoded Matching
============================================================
 원래 시스템 방식 + DB 기반 번호판 매칭:
   - ROI 하드코딩 (6칸 주차면)
   - YOLO plate 감지
   - OCR은 "힌트"로만 사용 (숫자만 추출)
   - DB 등록 차량 + 하드코딩 목록에서 fuzzy matching
   
 실제 카메라가 고화질이면 OCR로 해결되지만,
 모델하우스 미니카는 번호판이 작아서 OCR 한계.
 → DB 매칭으로 보완.

 회원가입 시 차량번호 등록 → DB에 저장 → 자동 반영.

 Run:
   cd backend
   python preprocess_frames.py
============================================================
"""
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np

# ============================================================
# Config
# ============================================================
FRAMES_DIR = Path("demo_assets/frames")
OUTPUT_DIR = Path("demo_assets/frame_results")
MODEL_PATH = "best.pt"

CONF_THRESHOLD = 0.25
CLASS_NAMES = ["car", "parkingspace", "plate"]

# 주차면 ROI (640x480 기준, 여유있게)
#SPOT_ROIS = {
#    1: (30,  110, 230, 280),
#    2: (195, 110, 420, 280),
#    3: (385, 110, 600, 280),
#    4: (15,  250, 230, 460),
#    5: (195, 250, 440, 460),
#    6: (405, 250, 630, 460),
#}

# 주차면 ROI (640x480 기준, 번호판 중심점 기준 타이트하게)
SPOT_ROIS = {
    1: (100, 170, 230, 240),
    2: (240, 170, 380, 240),
    3: (390, 170, 530, 240),
    4: (60,  300, 220, 380),
    5: (240, 300, 410, 380),
    6: (420, 300, 580, 380),
}

# 하드코딩 번호판 (데모 차량 6대)
HARDCODED_PLATES = [
    "33라 6538",
    "23마 3562",
    "52다 3682",
    "35우 9235",
    "68오 8269",
    "56가 9683",
]


def get_registered_plates():
    """
    DB에서 등록된 차량번호 가져오기.
    실패 시 하드코딩만 사용.
    """
    try:
        import django
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
        django.setup()
        
        from accounts.models import User
        db_plates = list(User.objects.exclude(car_number='')
                        .exclude(car_number__isnull=True)
                        .values_list('car_number', flat=True))
        
        # None 값 필터링 (혹시 모를 경우)
        db_plates = [p for p in db_plates if p and isinstance(p, str)]
        
        # 하드코딩 + DB 합치기 (중복 제거)
        all_plates = list(set(HARDCODED_PLATES + db_plates))
        print(f"✓ Loaded {len(all_plates)} registered plates:")
        print(f"  - {len(HARDCODED_PLATES)} hardcoded")
        print(f"  - {len(db_plates)} from DB")
        return all_plates
    
    except Exception as e:
        print(f"⚠ DB access failed: {e}")
        print(f"  Using {len(HARDCODED_PLATES)} hardcoded plates only")
        return HARDCODED_PLATES


def normalize_plate_text(text):
    """
    번호판 텍스트 정규화.
    영문 → 한글 변환 (OCR이 자주 헷갈림)
    """
    if not text:
        return text
    
    # 영문 자음 → 한글 변환
    replacements = {
        'ra': '라', 'la': '라',
        'ma': '마',
        'da': '다',
        'u': '우',
        'o': '오',
        'ga': '가',
    }
    
    text_lower = text.lower()
    for eng, kor in replacements.items():
        text_lower = text_lower.replace(eng, kor)
    
    return text_lower.strip()


def match_to_registered_plate(ocr_text, registered_plates):
    """
    OCR 결과를 등록된 번호판에 매칭.
    
    전략:
    1) 숫자 4자리 완전 일치 → 해당 번호판 반환
    2) 숫자 3자리 이상 일치 → 가장 유사한 것 반환
    3) 실패 → OCR 원본 반환 (정규화 적용)
    """
    if not ocr_text:
        return ''
    
    # OCR 텍스트 정규화
    normalized = normalize_plate_text(ocr_text)
    
    # 숫자만 추출
    ocr_digits = ''.join(c for c in ocr_text if c.isdigit())
    
    if len(ocr_digits) < 3:
        return ''  # 숫자 너무 적으면 무시
    
    # 1) 숫자 4자리 완전 일치
    for plate in registered_plates:
        if not plate:  # None 체크
            continue
        plate_digits = ''.join(c for c in plate if c.isdigit())
        if ocr_digits == plate_digits:
            return plate
    
    # 2) 숫자 3자리 이상 일치
    best_match = None
    best_score = 0
    
    for plate in registered_plates:
        if not plate:  # None 체크
            continue
        plate_digits = ''.join(c for c in plate if c.isdigit())
        
        # 숫자 길이가 같고
        if len(ocr_digits) == len(plate_digits):
            # 일치하는 숫자 개수
            matches = sum(1 for a, b in zip(ocr_digits, plate_digits) if a == b)
            if matches > best_score:
                best_score = matches
                best_match = plate
    
    if best_score >= 3:
        return best_match
    
    # 3) 매칭 실패 - 정규화된 OCR 결과 반환
    return normalized if normalized else ocr_text


def enhance_plate_crop(crop):
    """원래 ANPR 전처리 파이프라인."""
    if crop is None or crop.size == 0:
        return None
    
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    gray = cv2.bilateralFilter(gray, 10, 50, 50)
    
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    gray = cv2.dilate(gray, kernel, iterations=1)
    
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    h, w = thresh.shape[:2]
    if w < 200:
        scale = 200 / w
        thresh = cv2.resize(thresh, None, fx=scale, fy=scale,
                            interpolation=cv2.INTER_CUBIC)
    
    return thresh


def plate_center_in_roi(plate_box, roi_coords):
    """plate 중심점이 ROI 안에 있는지."""
    px1, py1, px2, py2 = plate_box
    pcx = (px1 + px2) / 2
    pcy = (py1 + py2) / 2
    
    rx1, ry1, rx2, ry2 = roi_coords
    return rx1 <= pcx <= rx2 and ry1 <= pcy <= ry2


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # 등록된 번호판 로드 (DB + 하드코딩)
    registered_plates = get_registered_plates()
    print()
    
    # YOLO
    try:
        from ultralytics import YOLO
    except ImportError:
        print("❌ ultralytics required: pip install ultralytics")
        sys.exit(1)
    
    # EasyOCR
    try:
        import easyocr
        print("Loading EasyOCR...")
        reader = easyocr.Reader(['ko', 'en'], gpu=False, verbose=False)
        print("✓ EasyOCR ready")
    except ImportError:
        print("❌ easyocr required: pip install easyocr")
        sys.exit(1)
    
    model = YOLO(MODEL_PATH)
    
    frames = sorted([f for f in FRAMES_DIR.iterdir()
                     if f.suffix.lower() in ('.png', '.jpg', '.jpeg')])
    
    if not frames:
        print(f"❌ No frames in {FRAMES_DIR}")
        sys.exit(1)
    
    print(f"\nProcessing {len(frames)} frames with ROI + DB matching...")
    print()
    
    for i, fpath in enumerate(frames):
        img = cv2.imread(str(fpath))
        if img is None:
            continue
        
        h, w = img.shape[:2]
        sx = w / 640.0
        sy = h / 480.0
        
        scaled_rois = {}
        for idx, (x1, y1, x2, y2) in SPOT_ROIS.items():
            scaled_rois[idx] = (
                int(x1 * sx), int(y1 * sy),
                int(x2 * sx), int(y2 * sy)
            )
        
        # YOLO - plate만
        results = model.predict(source=img, save=False, conf=CONF_THRESHOLD,
                                verbose=False)
        r = results[0]
        
        plates = []
        for box in r.boxes:
            cls_idx = int(box.cls[0])
            if cls_idx >= len(CLASS_NAMES):
                continue
            
            label = CLASS_NAMES[cls_idx]
            if label == 'plate':
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                conf = float(box.conf[0])
                plates.append({
                    'box': [x1, y1, x2, y2],
                    'conf': conf,
                })
        
        # 각 ROI별 처리
        # occupied = []
        # occupied_indices = set()
        
        # for spot_idx, roi_coords in scaled_rois.items():
        #     plates_in_roi = [p for p in plates 
        #                      if plate_center_in_roi(p['box'], roi_coords)]
            
        #     if not plates_in_roi:
        #         continue
            
        #     best_plate = max(plates_in_roi, key=lambda p: p['conf'])
        #     px1, py1, px2, py2 = best_plate['box']
            
        #     pad = 8
        #     cx1 = max(0, px1 - pad)
        #     cy1 = max(0, py1 - pad)
        #     cx2 = min(w, px2 + pad)
        #     cy2 = min(h, py2 + pad)
            
        #     crop = img[cy1:cy2, cx1:cx2]
            
        #     ocr_text = ''
        #     if crop.size > 0:
        #         # OCR 시도 (전처리 버전)
        #         enhanced = enhance_plate_crop(crop)
        #         if enhanced is not None:
        #             try:
        #                 ocr_results = reader.readtext(enhanced, detail=1)
        #                 parts = [r[1] for r in ocr_results if r[2] > 0.1]
        #                 ocr_text = ' '.join(parts).strip()
        #             except Exception:
        #                 pass
                
        #         # 원본으로도 시도
        #         if not ocr_text or len(''.join(c for c in ocr_text if c.isdigit())) < 3:
        #             try:
        #                 ocr2 = reader.readtext(crop, detail=1)
        #                 parts2 = [r[1] for r in ocr2 if r[2] > 0.1]
        #                 ocr_text = ' '.join(parts2).strip()
        #             except Exception:
        #                 pass
            
        #     # DB 매칭
        #     matched_plate = match_to_registered_plate(ocr_text, registered_plates)
            
        #     occupied_indices.add(spot_idx)
        #     occupied.append({
        #         'index': spot_idx,
        #         'plate_text': matched_plate,
        #         'ocr_raw': ocr_text,  # 디버깅용
        #         'conf': round(best_plate['conf'], 3),
        #         'box': best_plate['box'],
        #     })
        
        # empty = sorted([i for i in range(1, 7) if i not in occupied_indices])

        # === plate-to-ROI 1:1 할당 ===
        # 각 plate를 가장 가까운 ROI 중심에 할당 (한 plate는 한 ROI만)
        plate_assignments = {}  # plate_idx -> spot_idx
        
        for p_idx, plate in enumerate(plates):
            px1, py1, px2, py2 = plate['box']
            pcx = (px1 + px2) / 2
            pcy = (py1 + py2) / 2
            
            # 이 plate 중심이 들어가는 ROI 중에서 중심 거리 최소인 거 선택
            best_spot = None
            best_dist = float('inf')
            for spot_idx, (rx1, ry1, rx2, ry2) in scaled_rois.items():
                if not (rx1 <= pcx <= rx2 and ry1 <= pcy <= ry2):
                    continue
                rcx = (rx1 + rx2) / 2
                rcy = (ry1 + ry2) / 2
                dist = (pcx - rcx) ** 2 + (pcy - rcy) ** 2
                if dist < best_dist:
                    best_dist = dist
                    best_spot = spot_idx
            
            if best_spot is not None:
                plate_assignments[p_idx] = best_spot
        
        # === 각 ROI별로 할당된 plate 중 conf 최고 선택 ===
        occupied = []
        occupied_indices = set()
        
        spot_to_plates = {}  # spot_idx -> [plate_idx, ...]
        for p_idx, spot_idx in plate_assignments.items():
            spot_to_plates.setdefault(spot_idx, []).append(p_idx)
        
        for spot_idx, p_indices in spot_to_plates.items():
            # 이 자리에 할당된 plate 중 conf 최고
            best_plate_idx = max(p_indices, key=lambda i: plates[i]['conf'])
            best_plate = plates[best_plate_idx]
            px1, py1, px2, py2 = best_plate['box']
            
            pad = 8
            cx1 = max(0, px1 - pad)
            cy1 = max(0, py1 - pad)
            cx2 = min(w, px2 + pad)
            cy2 = min(h, py2 + pad)
            
            crop = img[cy1:cy2, cx1:cx2]
            
            ocr_text = ''
            if crop.size > 0:
                enhanced = enhance_plate_crop(crop)
                if enhanced is not None:
                    try:
                        ocr_results = reader.readtext(enhanced, detail=1)
                        parts = [r[1] for r in ocr_results if r[2] > 0.1]
                        ocr_text = ' '.join(parts).strip()
                    except Exception:
                        pass
                
                if not ocr_text or len(''.join(c for c in ocr_text if c.isdigit())) < 3:
                    try:
                        ocr2 = reader.readtext(crop, detail=1)
                        parts2 = [r[1] for r in ocr2 if r[2] > 0.1]
                        ocr_text = ' '.join(parts2).strip()
                    except Exception:
                        pass
            
            matched_plate = match_to_registered_plate(ocr_text, registered_plates)
            
            occupied_indices.add(spot_idx)
            occupied.append({
                'index': spot_idx,
                'plate_text': matched_plate,
                'ocr_raw': ocr_text,
                'conf': round(best_plate['conf'], 3),
                'box': best_plate['box'],
            })
        
        empty = sorted([i for i in range(1, 7) if i not in occupied_indices])
        
        result_data = {
            'frame': fpath.name,
            'occupied': occupied,
            'empty': empty,
            'raw_counts': {
                'cars': len(occupied),
                'plates_detected': len(plates),
            },
        }
        
        out_path = OUTPUT_DIR / f"{fpath.stem}.json"
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(result_data, f, ensure_ascii=False, indent=2)
        
        if (i + 1) % 30 == 0 or i == 0 or i == len(frames) - 1:
            plate_info = []
            for o in occupied:
                text = o.get('plate_text', '?')
                raw = o.get('ocr_raw', '')
                if text != raw and raw:
                    plate_info.append(f"#{o['index']}:{text}(ocr:{raw})")
                else:
                    plate_info.append(f"#{o['index']}:{text}")
            
            print(f"  [{i+1:>3}/{len(frames)}] {fpath.name}: "
                  f"{len(occupied)} cars {' '.join(plate_info)}")
    
    print(f"\n✓ Done! {len(frames)} JSONs saved to {OUTPUT_DIR}/")
    print("Restart server: python manage.py runserver")


if __name__ == '__main__':
    main()
