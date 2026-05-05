import React, { useEffect, useState, useCallback, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { api, frameUrl } from '../api.js';
import ParkingGrid from './ParkingGrid.jsx';
import RecommendationPanel from './RecommendationPanel.jsx';
import StatsPanel from './StatsPanel.jsx';
import DemoController from './DemoController.jsx';
import LiveFrame from './LiveFrame.jsx';

const POLL_INTERVAL_MS = 1500;

export default function Dashboard({ user }) {
  const { t } = useTranslation();
  const [state, setState] = useState(null);
  const [error, setError] = useState(null);
  const [toast, setToast] = useState(null);
  const prevSummaryRef = useRef(null);

  const fetchState = useCallback(async () => {
    try {
      const s = await api.getState();
      setState(s);
      setError(null);

      // 빈자리 발생 토스트
      const prev = prevSummaryRef.current;
      if (prev && s.summary.empty > prev.empty) {
        const count = s.summary.empty - prev.empty;
        setToast(t('dashboard.emptySpotToast', { count }));
        setTimeout(() => setToast(null), 3500);
      }
      prevSummaryRef.current = s.summary;
    } catch (e) {
      setError(e.message);
    }
  }, [t]);

  useEffect(() => {
    fetchState();
    const id = setInterval(fetchState, POLL_INTERVAL_MS);
    return () => clearInterval(id);
  }, [fetchState]);

  if (!state) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-12 text-center text-slate-400">
        {error ? <span className="text-bad">{error}</span> : t('common.loading')}
      </div>
    );
  }

  const { spaces, summary, recommendation, current_frame, demo, weekday_stats } = state;
  const recommendedIndex = recommendation?.recommended_index;

  return (
    <div className="max-w-7xl mx-auto px-4 py-6 lg:py-8 grid grid-cols-12 gap-4 lg:gap-6 animate-fade-in">
      {/* 헤딩 */}
      <div className="col-span-12 flex items-baseline justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-xl lg:text-2xl font-semibold tracking-tight">
            {t('dashboard.title')}
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            {user
              ? <>{t('dashboard.myCar')} <span className="text-accent font-medium">{user.car_number || t('dashboard.notRegistered')}</span> · {t('dashboard.realtimeUpdating')}</>
              : <>{t('dashboard.notLoggedIn')} · {t('dashboard.loginForRecommendation')}</>}
          </p>
        </div>

        <div className="flex items-center gap-2 text-xs">
          <SummaryPill label={t('dashboard.summaryTotal')} value={summary.total} tone="neutral" />
          <SummaryPill label={t('dashboard.summaryResident')} value={summary.occupied - summary.visitor} tone="bad" />
          <SummaryPill label={t('dashboard.summaryVisitor')} value={summary.visitor} tone="warn" />
          <SummaryPill label={t('dashboard.summaryEmpty')} value={summary.empty} tone="ok" />
        </div>
      </div>

      {/* 좌측: 주차 그리드 + 라이브 프레임 */}
      <section className="col-span-12 lg:col-span-7 space-y-4 lg:space-y-6">
        <Card>
          <CardHeader title={t('dashboard.parkingStatusTitle')} subtitle={t('dashboard.parkingStatusSubtitle')} />
          <ParkingGrid spaces={spaces} recommendedIndex={recommendedIndex} />
        </Card>

        <Card>
          <CardHeader
            title={t('dashboard.cameraTitle')}
            subtitle={demo ? `${t('dashboard.cameraScenario')} ${demo.step_index + 1}/${demo.total_steps} · ${demo.description}` : '—'}
            right={
              <span className="text-[10px] text-slate-500 tracking-wider">
                {current_frame ? new Date(current_frame.captured_at).toLocaleTimeString() : '—'}
              </span>
            }
          />
          <LiveFrame
            imageUrl={current_frame?.image_url ? frameUrl(current_frame.image_url) : null}
            spaces={spaces}
            recommendedIndex={recommendedIndex}
          />
        </Card>
      </section>

      {/* 우측: 추천 + 데모 컨트롤 + 통계 */}
      <aside className="col-span-12 lg:col-span-5 space-y-4 lg:space-y-6">
        <RecommendationPanel
          recommendation={recommendation}
          loggedIn={!!user}
        />
        <DemoController demo={demo} onChange={fetchState} />
        <StatsPanel weekdayStats={weekday_stats} spaces={spaces} />
      </aside>

      {/* 토스트 */}
      {toast && (
        <div className="fixed bottom-6 right-6 px-4 py-3 rounded-lg bg-ok/15 border border-ok/40 text-ok text-sm shadow-soft animate-fade-in">
          {toast}
        </div>
      )}
    </div>
  );
}

function Card({ children }) {
  return (
    <div className="rounded-xl bg-slate1 border border-edge/40 shadow-soft overflow-hidden">
      {children}
    </div>
  );
}

function CardHeader({ title, subtitle, right }) {
  return (
    <div className="px-4 lg:px-5 pt-4 pb-3 flex items-baseline justify-between gap-2 border-b border-edge/30">
      <div>
        <h2 className="text-base font-medium">{title}</h2>
        {subtitle && <p className="text-xs text-slate-400 mt-0.5">{subtitle}</p>}
      </div>
      {right}
    </div>
  );
}

function SummaryPill({ label, value, tone }) {
  const tones = {
    neutral: 'bg-slate2 text-slate-300 border-edge',
    ok:      'bg-ok/10 text-ok border-ok/30',
    warn:    'bg-warn/10 text-warn border-warn/30',
    bad:     'bg-bad/10 text-bad border-bad/30',
  };
  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md border ${tones[tone]}`}>
      <span className="text-[10px] uppercase tracking-wider opacity-70">{label}</span>
      <span className="font-semibold">{value}</span>
    </span>
  );
}
