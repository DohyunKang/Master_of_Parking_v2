import React from 'react';
import { useTranslation } from 'react-i18next';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from 'recharts';

export default function StatsPanel({ weekdayStats, spaces }) {
  const { t, i18n } = useTranslation();
  
  // 요일을 현재 언어로 표시
  const weekdayShort = {
    ko: { Mon: '월', Tue: '화', Wed: '수', Thu: '목', Fri: '금', Sat: '토', Sun: '일' },
    ja: { Mon: '月', Tue: '火', Wed: '水', Thu: '木', Fri: '金', Sat: '土', Sun: '日' },
    en: { Mon: 'Mon', Tue: 'Tue', Wed: 'Wed', Thu: 'Thu', Fri: 'Fri', Sat: 'Sat', Sun: 'Sun' },
  };
  const lang = i18n.language || 'ko';
  const shortMap = weekdayShort[lang] || weekdayShort.ko;

  const data = Object.entries(weekdayStats || {}).map(([day, v]) => ({
    day: shortMap[day] || day,
    avg: v.avg_duration_min || 0,
    count: v.count || 0,
  }));

  const ratio = spaces && spaces.length
    ? Math.round((spaces.filter(s => s.is_occupied).length / spaces.length) * 100)
    : 0;

  return (
    <div className="rounded-xl bg-slate1 border border-edge/40 shadow-soft p-5">
      <div className="flex items-baseline justify-between mb-1">
        <h3 className="text-base font-medium">{t('stats.title')}</h3>
        <span className="text-xs text-slate-400">{t('stats.last4Weeks')}</span>
      </div>
      <p className="text-xs text-slate-400">{t('stats.currentOccupancy')} <span className="text-accent font-semibold">{ratio}%</span></p>

      <div className="mt-4">
        <div className="text-[11px] uppercase tracking-wider text-slate-500 mb-2">
          {t('stats.weekdayAverage')}
        </div>
        <div style={{ width: '100%', height: 160 }}>
          <ResponsiveContainer>
            <BarChart data={data} margin={{ top: 4, right: 8, left: -16, bottom: 0 }}>
              <CartesianGrid stroke="#2A313D" strokeDasharray="2 4" vertical={false} />
              <XAxis dataKey="day" stroke="#7C8595" fontSize={11} tickLine={false} axisLine={{ stroke: '#39414F' }} />
              <YAxis stroke="#7C8595" fontSize={11} tickLine={false} axisLine={false} />
              <Tooltip
                cursor={{ fill: 'rgba(91,141,239,0.08)' }}
                contentStyle={{
                  background: '#161A22',
                  border: '1px solid #39414F',
                  borderRadius: 8,
                  fontSize: 12,
                  color: '#E8ECF2',
                }}
                formatter={(value, name) => {
                  if (name === 'avg') return [`${Math.round(value)}${t('common.minute')}`, t('stats.average')];
                  return [value, name];
                }}
              />
              <Bar dataKey="avg" fill="#5B8DEF" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
