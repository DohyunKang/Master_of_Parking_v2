import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';

/**
 * 실시간 카메라 프레임 + ROI 오버레이.
 * 좌표는 backend/parking_status/grayscale.py의 SPACE_ROI_NORMALIZED와 동일.
 */
const ROI = {
  1: { x1: 0.05, y1: 0.20, x2: 0.32, y2: 0.50 },
  2: { x1: 0.34, y1: 0.20, x2: 0.62, y2: 0.50 },
  3: { x1: 0.64, y1: 0.20, x2: 0.95, y2: 0.50 },
  4: { x1: 0.05, y1: 0.55, x2: 0.32, y2: 0.85 },
  5: { x1: 0.34, y1: 0.55, x2: 0.62, y2: 0.85 },
  6: { x1: 0.64, y1: 0.55, x2: 0.95, y2: 0.85 },
};

export default function LiveFrame({ imageUrl, spaces, recommendedIndex }) {
  const { t } = useTranslation();
  const [showOverlay, setShowOverlay] = useState(true);

  if (!imageUrl) {
    return (
      <div className="aspect-video bg-slate2 grid place-items-center text-sm text-slate-500">
        {t('liveFrame.waitingVideo')}
      </div>
    );
  }

  return (
    <div className="relative">
      <img
        src={imageUrl}
        alt={t('liveFrame.cameraAlt')}
        className="w-full block"
        style={{ aspectRatio: '16/10', objectFit: 'cover' }}
      />

      {showOverlay && spaces && (
        <div className="absolute inset-0 pointer-events-none">
          {spaces.map((sp) => {
            const roi = ROI[sp.index];
            if (!roi) return null;
            const isRec = sp.index === recommendedIndex;
            const tone = sp.is_visitor
              ? 'border-warn shadow-[0_0_0_1px_rgba(242,193,78,0.5)]'
              : sp.is_occupied
                ? 'border-bad shadow-[0_0_0_1px_rgba(239,77,77,0.45)]'
                : isRec
                  ? 'border-accent shadow-[0_0_0_2px_rgba(91,141,239,0.6)]'
                  : 'border-ok shadow-[0_0_0_1px_rgba(33,208,122,0.45)]';
            return (
              <div
                key={sp.index}
                className={`absolute border rounded-md transition ${tone} ${isRec ? 'animate-pulse-soft' : ''}`}
                style={{
                  left:   `${roi.x1 * 100}%`,
                  top:    `${roi.y1 * 100}%`,
                  width:  `${(roi.x2 - roi.x1) * 100}%`,
                  height: `${(roi.y2 - roi.y1) * 100}%`,
                }}
              >
                <span
                  className={`absolute -top-2 left-1.5 px-1.5 py-0.5 text-[10px] rounded ${
                    sp.is_occupied
                      ? sp.is_visitor ? 'bg-warn text-black' : 'bg-bad text-white'
                      : isRec ? 'bg-accent text-white' : 'bg-ok text-black'
                  }`}
                >
                  #{sp.index} {sp.plate_text || (isRec ? t('liveFrame.recommended') : t('liveFrame.emptySpot'))}
                </span>
              </div>
            );
          })}
        </div>
      )}

      <button
        onClick={() => setShowOverlay((v) => !v)}
        className="absolute top-2 right-2 text-[11px] px-2 py-1 rounded bg-black/60 hover:bg-black/80 backdrop-blur border border-white/10"
      >
        {showOverlay ? t('liveFrame.hideRoi') : t('liveFrame.showRoi')}
      </button>
    </div>
  );
}
