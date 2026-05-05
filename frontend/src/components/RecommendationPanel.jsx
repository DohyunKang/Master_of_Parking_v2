import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';

export default function RecommendationPanel({ recommendation, loggedIn }) {
  const { t } = useTranslation();
  const [expanded, setExpanded] = useState(true);

  if (!recommendation || recommendation.recommended_index == null) {
    return (
      <div className="rounded-xl bg-slate1 border border-edge/40 p-5 shadow-soft">
        <h3 className="text-base font-medium">{t('recommendation.title')}</h3>
        <p className="text-sm text-slate-400 mt-2">
          {loggedIn
            ? t('recommendation.noRecommendation')
            : t('recommendation.loginPrompt')}
        </p>
      </div>
    );
  }

  const recommended = recommendation.candidates.find(
    (c) => c.index === recommendation.recommended_index
  );
  const others = recommendation.candidates.filter(
    (c) => c.index !== recommendation.recommended_index
  );

  return (
    <div className="rounded-xl bg-slate1 border border-edge/40 shadow-soft overflow-hidden">
      <div className="px-5 pt-4 pb-3 border-b border-edge/30 flex items-center justify-between">
        <div>
          <h3 className="text-base font-medium">{t('recommendation.title')}</h3>
          <p className="text-xs text-slate-400 mt-0.5">
            {t('recommendation.subtitle')}
          </p>
        </div>
        <button
          onClick={() => setExpanded((v) => !v)}
          className="text-xs text-slate-400 hover:text-white"
        >
          {expanded ? t('recommendation.expanded') : t('recommendation.collapsed')}
        </button>
      </div>

      {/* 메인 추천 */}
      <div className="p-5 border-b border-edge/30">
        <div className="flex items-center justify-between">
          <div>
            <div className="text-xs text-slate-400">{t('recommendation.recommendedSpot')}</div>
            <div className="text-3xl font-semibold mt-1">SPOT #{recommended.index}</div>
          </div>
          <div className="text-right">
            <div className="text-xs text-slate-400">{t('recommendation.totalScore')}</div>
            <div className="text-2xl font-semibold text-accent mt-1">
              {Math.round(recommended.final_score)}
              <span className="text-sm text-slate-500"> / 100</span>
            </div>
          </div>
        </div>

        {expanded && (
          <div className="mt-4 space-y-2">
            <BreakdownBar label={t('recommendation.spatialValue')}  score={recommended.breakdown.spatial}  hint={t('recommendation.spatialHint')} tone="blue"   />
            <BreakdownBar label={t('recommendation.personalPattern')}  score={recommended.breakdown.personal} hint={t('recommendation.personalHint')}  tone="purple" />
            <BreakdownBar label={t('recommendation.neighborExit')}  score={recommended.breakdown.neighbor} hint={t('recommendation.neighborHint')} tone="green"  />
            <BreakdownBar label={t('recommendation.blockingRisk')}  score={recommended.breakdown.blocking} hint={t('recommendation.blockingHint')} tone="red" reverse />

            {recommended.neighbors && recommended.neighbors.length > 0 && (
              <div className="mt-3 pt-3 border-t border-edge/30 space-y-1">
                <div className="text-[11px] uppercase tracking-wider text-slate-500">
                  {t('recommendation.neighborAnalysis')}
                </div>
                {recommended.neighbors.map((n) => (
                  <div key={n.neighbor_index} className="text-xs flex items-center gap-2">
                    <span className="text-slate-400">SPOT #{n.neighbor_index}</span>
                    <span className="text-slate-300">{n.plate_text}</span>
                    <span className="text-slate-500">·</span>
                    <span className={n.remaining_min < 60 ? 'text-ok' : 'text-slate-400'}>
                      {t('recommendation.expectedExitIn', { min: Math.round(n.remaining_min) })}
                    </span>
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate2 text-slate-400">
                      {n.confidence}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* 다른 후보들 */}
      {expanded && others.length > 0 && (
        <div className="p-5 bg-slate1/50">
          <div className="text-[11px] uppercase tracking-wider text-slate-500 mb-2">
            {t('recommendation.otherCandidates')}
          </div>
          <div className="space-y-1.5">
            {others.map((c) => (
              <div key={c.index} className="flex items-center gap-3 text-sm">
                <span className="w-12 text-slate-400">#{c.index}</span>
                <div className="flex-1 h-1.5 bg-slate2 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-slate-400/60"
                    style={{ width: `${Math.max(0, Math.min(100, c.final_score))}%` }}
                  />
                </div>
                <span className="text-xs text-slate-400 w-10 text-right">
                  {Math.round(c.final_score)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function BreakdownBar({ label, score, hint, tone, reverse = false }) {
  // reverse: 점수가 높을수록 나쁜 항목 (차단 위험)
  const tones = {
    blue:   'bg-accent',
    purple: 'bg-purple-400',
    green:  'bg-ok',
    red:    'bg-bad',
  };
  const pct = Math.max(0, Math.min(100, score));

  return (
    <div className="text-xs">
      <div className="flex items-center justify-between">
        <span className="text-slate-300">{label}</span>
        <span className={`font-semibold ${reverse ? 'text-bad' : 'text-slate-200'}`}>
          {reverse && score > 0 ? '−' : ''}{Math.round(score)}
        </span>
      </div>
      <div className="mt-1 h-1.5 bg-slate2 rounded-full overflow-hidden">
        <div className={`h-full ${tones[tone]}`} style={{ width: `${pct}%` }} />
      </div>
      <div className="text-[10px] text-slate-500 mt-0.5">{hint}</div>
    </div>
  );
}
