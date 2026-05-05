import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { api } from '../api.js';

export default function NoticesPage({ user }) {
  const { t, i18n } = useTranslation();
  const [notices, setNotices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [isImportant, setIsImportant] = useState(false);
  const [error, setError] = useState(null);

  const isAdmin = user?.is_staff;
  const localeMap = { ko: 'ko-KR', ja: 'ja-JP', en: 'en-US' };
  const locale = localeMap[i18n.language] || 'ko-KR';

  const loadNotices = async () => {
    try {
      const r = await api.listNotices();
      setNotices(r.notices);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadNotices();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!title.trim() || !content.trim()) {
      alert(t('notices.inputRequired'));
      return;
    }
    try {
      await api.createNotice(title, content, isImportant);
      setTitle('');
      setContent('');
      setIsImportant(false);
      setShowForm(false);
      loadNotices();
    } catch (e) {
      alert(t('notices.createFailed') + ': ' + e.message);
    }
  };

  const handleDelete = async (id) => {
    if (!confirm(t('notices.deleteConfirm'))) return;
    try {
      await api.deleteNotice(id);
      loadNotices();
    } catch (e) {
      alert(t('notices.deleteFailed') + ': ' + e.message);
    }
  };

  if (loading) {
    return <div className="p-8 text-center text-slate-400">{t('common.loading')}</div>;
  }

  return (
    <div className="max-w-4xl mx-auto px-4 py-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white">{t('notices.title')}</h1>
          <p className="text-sm text-slate-400 mt-1">
            {t('notices.subtitle')}
          </p>
        </div>
        {isAdmin && (
          <button
            onClick={() => setShowForm(!showForm)}
            className="px-4 py-2 bg-accent text-white rounded-md hover:bg-accent/90 text-sm"
          >
            {showForm ? t('notices.cancel') : t('notices.writeNotice')}
          </button>
        )}
      </div>

      {showForm && isAdmin && (
        <form onSubmit={handleCreate} className="mb-6 p-4 bg-slate1/50 rounded-lg border border-edge/40">
          <input
            type="text"
            placeholder={t('notices.placeholderTitle')}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full px-3 py-2 mb-2 bg-slate2 border border-edge/40 rounded text-white"
          />
          <textarea
            placeholder={t('notices.placeholderContent')}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            rows="5"
            className="w-full px-3 py-2 mb-2 bg-slate2 border border-edge/40 rounded text-white"
          />
          <label className="flex items-center gap-2 mb-3 text-sm text-slate-300">
            <input
              type="checkbox"
              checked={isImportant}
              onChange={(e) => setIsImportant(e.target.checked)}
            />
            {t('notices.important')}
          </label>
          <button
            type="submit"
            className="px-4 py-2 bg-accent text-white rounded-md hover:bg-accent/90"
          >
            {t('notices.submit')}
          </button>
        </form>
      )}

      <div className="space-y-3">
        {notices.length === 0 ? (
          <div className="p-8 text-center text-slate-500 bg-slate1/30 rounded-lg">
            {t('notices.empty')}
          </div>
        ) : (
          notices.map((notice) => (
            <div
              key={notice.id}
              className={`p-4 rounded-lg border ${
                notice.is_important
                  ? 'bg-red-500/10 border-red-500/30'
                  : 'bg-slate1/40 border-edge/40'
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    {notice.is_important && (
                      <span className="px-2 py-0.5 text-xs bg-red-500 text-white rounded font-bold">
                        {t('notices.importantBadge')}
                      </span>
                    )}
                    <h3 className="font-bold text-white">{notice.title}</h3>
                  </div>
                  <p className="text-slate-300 text-sm whitespace-pre-wrap mt-2">
                    {notice.content}
                  </p>
                  <div className="flex items-center gap-2 mt-3 text-xs text-slate-500">
                    <span>{notice.author?.nickname || t('notices.defaultAuthor')}</span>
                    <span>·</span>
                    <span>{new Date(notice.created_at).toLocaleString(locale)}</span>
                  </div>
                </div>
                {isAdmin && (
                  <button
                    onClick={() => handleDelete(notice.id)}
                    className="text-xs text-red-400 hover:text-red-300"
                  >
                    {t('notices.delete')}
                  </button>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
