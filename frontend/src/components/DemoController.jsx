import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { api } from '../api.js';

export default function DemoController({ demo, onChange }) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  if (!demo) return null;

  const wrap = async (fn) => {
    setBusy(true);
    try { await fn(); await onChange(); }
    catch (e) { console.error(e); }
    finally { setBusy(false); }
  };

  const isManual = demo.mode === 'MANUAL';

  return (
    <div className="rounded-xl bg-slate1 border border-edge/40 shadow-soft p-5">
      <div className="flex items-center justify-between mb-3">
        <div>
          <h3 className="text-base font-medium">{t('demo.title')}</h3>
          <p className="text-xs text-slate-400 mt-0.5">
            {t('demo.subtitle')}
          </p>
        </div>
        <span
          className={`text-[10px] px-2 py-0.5 rounded border ${
            isManual
              ? 'bg-warn/10 text-warn border-warn/30'
              : 'bg-ok/10 text-ok border-ok/30'
          }`}
        >
          {isManual ? t('demo.manual') : t('demo.auto')}
        </span>
      </div>

      <div className="text-xs text-slate-500 mb-3">
        {t('demo.progress')}
      </div>
      <div className="h-2 bg-slate2 rounded-full overflow-hidden mb-3">
        <div
          className="h-full bg-accent transition-all"
          style={{ width: `${((demo.step_index + 1) / demo.total_steps) * 100}%` }}
        />
      </div>
      <div className="text-xs text-slate-300 mb-4">
        <span className="text-slate-500">{t('demo.step')} {demo.step_index + 1} / {demo.total_steps}</span>
        <span className="mx-2 text-slate-600">·</span>
        <span>{demo.description}</span>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <button
          disabled={busy}
          onClick={() => wrap(() => api.setDemoMode(isManual ? 'AUTO' : 'MANUAL'))}
          className="px-3 py-2 text-sm rounded-md border border-edge hover:bg-slate2 disabled:opacity-50"
        >
          {isManual ? t('demo.autoResume') : t('demo.manualMode')}
        </button>
        <button
          disabled={busy}
          onClick={() => wrap(() => api.demoReset())}
          className="px-3 py-2 text-sm rounded-md border border-edge hover:bg-slate2 disabled:opacity-50"
        >
          {t('demo.reset')}
        </button>
        <button
          disabled={busy || !isManual}
          onClick={() => wrap(() => api.demoStep(false))}
          className="px-3 py-2 text-sm rounded-md border border-edge hover:bg-slate2 disabled:opacity-30"
        >
          {t('demo.previous')}
        </button>
        <button
          disabled={busy || !isManual}
          onClick={() => wrap(() => api.demoStep(true))}
          className="px-3 py-2 text-sm rounded-md bg-accent hover:bg-accent/90 text-white disabled:opacity-30"
        >
          {t('demo.next')}
        </button>
      </div>

      <div className="mt-4 pt-3 border-t border-edge/30 text-[10px] text-slate-500 leading-relaxed">
        {t('demo.description')}
      </div>
    </div>
  );
}
