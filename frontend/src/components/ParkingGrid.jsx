import React from 'react';
import { useTranslation } from 'react-i18next';

export default function ParkingGrid({ spaces, recommendedIndex }) {
  const { t } = useTranslation();
  // index 1~6를 row 0(1,2,3) / row 1(4,5,6)으로
  const sorted = [...spaces].sort((a, b) => a.index - b.index);

  return (
    <div className="p-4 lg:p-5">
      <div className="text-center text-xs text-slate-500 mb-2 tracking-widest">⇩⇧ {t('parkingGrid.entrance')} ⇩⇧</div>
      <div className="grid grid-cols-3 gap-3">
        {sorted.map((sp) => (
          <SpaceCell key={sp.index} space={sp} isRecommended={sp.index === recommendedIndex} />
        ))}
      </div>
      <div className="text-center text-xs text-slate-500 mt-3 tracking-widest">━━━ {t('parkingGrid.noEntry')} ━━━</div>
    </div>
  );
}

function SpaceCell({ space, isRecommended }) {
  const { t } = useTranslation();
  const { is_occupied, is_visitor, plate_text, prediction, user_set_exit_time, index } = space;

  let state = 'empty';
  if (is_occupied && is_visitor) state = 'visitor';
  else if (is_occupied) state = 'occupied';
  if (!is_occupied && isRecommended) state = 'recommended';

  const styles = {
    empty:       'bg-ok/10 border-ok/30 text-ok',
    occupied:    'bg-bad/10 border-bad/30 text-bad',
    visitor:     'bg-warn/10 border-warn/40 text-warn',
    recommended: 'bg-accent/15 border-accent/60 text-accent shadow-glow animate-pulse-soft',
  };

  return (
    <div
      className={`relative rounded-lg border ${styles[state]} px-3 py-3 min-h-[110px] flex flex-col`}
    >
      <div className="flex items-center justify-between text-[10px] tracking-wider opacity-70">
        <span>{t('parkingGrid.spot')} #{index}</span>
        {isRecommended && (
          <span className="px-1.5 py-0.5 rounded bg-accent text-white font-semibold">
            {t('parkingGrid.recommended')}
          </span>
        )}
      </div>

      {state === 'empty' && (
        <div className="flex-1 grid place-items-center text-sm font-medium opacity-80">
          {t('parkingGrid.emptySpot')}
        </div>
      )}

      {state === 'recommended' && (
        <div className="flex-1 grid place-items-center text-center">
          <div>
            <div className="text-sm font-semibold">{t('parkingGrid.recommendedSpot')}</div>
            <div className="text-[10px] opacity-70 mt-0.5">{t('parkingGrid.aiBased')}</div>
          </div>
        </div>
      )}

      {state === 'visitor' && (
        <div className="flex-1 grid place-items-center text-center">
          <div className="text-sm font-semibold">{t('parkingGrid.visitorVehicle')}</div>
          <div className="text-[10px] opacity-70 mt-1">{t('parkingGrid.plateNotRegistered')}</div>
        </div>
      )}

      {state === 'occupied' && (
        <div className="flex-1 mt-1.5">
          <div className="text-sm font-semibold leading-tight">{plate_text}</div>
          <div className="mt-2 space-y-1 text-[11px] opacity-90">
            {prediction ? (
              <PredictionRow pred={prediction} />
            ) : (
              <div className="opacity-60">{t('parkingGrid.noPrediction')}</div>
            )}
            <div className="opacity-70">
              {t('parkingGrid.setExit')}: {user_set_exit_time || t('parkingGrid.notSet')}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function PredictionRow({ pred }) {
  const { t } = useTranslation();
  const conf = pred.confidence;  // low | mid | high
  const dot = conf === 'high' ? 'bg-ok' : conf === 'mid' ? 'bg-warn' : 'bg-bad';

  // 예상 출차 시각을 시:분 으로
  const time = pred.estimated_exit_time
    ? new Date(pred.estimated_exit_time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    : '—';

  return (
    <>
      <div className="flex items-center gap-1.5">
        <span className={`w-1.5 h-1.5 rounded-full ${dot}`} />
        <span>{t('parkingGrid.expectedExit')}: <span className="font-semibold">{time}</span></span>
      </div>
      <div className="opacity-70 pl-3">
        {t('parkingGrid.remaining')} {Math.round(pred.remaining_min)}{t('common.minute')}
        <span className="opacity-60"> ± {Math.round(pred.std_min)}{t('common.minute')}</span>
      </div>
    </>
  );
}
