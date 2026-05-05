import React, { useEffect, useState, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { api } from '../api.js';

const WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

export default function MyPage({ user, onUserUpdate }) {
  const { t } = useTranslation();
  const [items, setItems] = useState({});
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [profileImage, setProfileImage] = useState(user?.profile_image);
  const fileInputRef = useRef(null);

  // 프로필 편집 상태
  const [editing, setEditing] = useState(false);
  const [editNickname, setEditNickname] = useState(user?.nickname || '');
  const [editCarNumber, setEditCarNumber] = useState(user?.car_number || '');
  const [editError, setEditError] = useState(null);
  const [editSaving, setEditSaving] = useState(false);

  useEffect(() => {
    if (!user) return;
    api.myTimesets().then((r) => {
      const m = {};
      for (const it of r.items || []) m[it.weekday] = it.exit_time || '';
      setItems(m);
    }).catch(() => {});
  }, [user]);

  useEffect(() => {
    setProfileImage(user?.profile_image);
    setEditNickname(user?.nickname || '');
    setEditCarNumber(user?.car_number || '');
  }, [user]);

  if (!user) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-12 text-center text-slate-400">
        {t('mypage.loginRequired')}
      </div>
    );
  }

  const save = async (wk, time) => {
    setBusy(true);
    try {
      await api.upsertTimeset(wk, time || null);
      setItems((p) => ({ ...p, [wk]: time || '' }));
    } finally { setBusy(false); }
  };

  const handleImageUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (file.size > 5 * 1024 * 1024) {
      alert(t('mypage.fileSizeLimit'));
      return;
    }

    setUploading(true);
    try {
      const r = await api.uploadProfileImage(file);
      setProfileImage(r.user.profile_image);
      if (onUserUpdate) onUserUpdate(r.user);
      alert(t('mypage.photoUpdated'));
    } catch (err) {
      alert(t('mypage.uploadFailed') + ': ' + err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setEditError(null);

    if (!editNickname.trim()) {
      setEditError(t('mypage.nicknameRequired'));
      return;
    }
    if (!editCarNumber.trim()) {
      setEditError(t('mypage.carNumberRequired'));
      return;
    }

    setEditSaving(true);
    try {
      const r = await api.updateProfile(editNickname.trim(), editCarNumber.trim());
      if (onUserUpdate) onUserUpdate(r.user);
      setEditing(false);
      alert(t('mypage.profileUpdated'));
    } catch (err) {
      // 에러 메시지 매핑
      const errMsg = err.message;
      if (errMsg.includes('nickname_taken')) {
        setEditError(t('mypage.nicknameTaken'));
      } else if (errMsg.includes('car_number_taken')) {
        setEditError(t('mypage.carNumberTaken'));
      } else if (errMsg.includes('nickname_required')) {
        setEditError(t('mypage.nicknameRequired'));
      } else if (errMsg.includes('car_number_required')) {
        setEditError(t('mypage.carNumberRequired'));
      } else {
        setEditError(t('mypage.updateFailed') + ': ' + errMsg);
      }
    } finally {
      setEditSaving(false);
    }
  };

  const handleCancelEdit = () => {
    setEditNickname(user.nickname || '');
    setEditCarNumber(user.car_number || '');
    setEditError(null);
    setEditing(false);
  };

  return (
    <div className="max-w-3xl mx-auto px-4 py-8 space-y-6 animate-fade-in">
      <div className="rounded-xl bg-slate1 border border-edge/40 shadow-soft p-6">
        <div className="flex items-center gap-4">
          {/* 프로필 사진 */}
          <div className="relative">
            <div className="w-20 h-20 rounded-full overflow-hidden bg-slate2 border-2 border-edge/40">
              {profileImage ? (
                <img
                  src={profileImage}
                  alt="profile"
                  className="w-full h-full object-cover"
                />
              ) : (
                <div className="w-full h-full grid place-items-center text-2xl text-slate-400">
                  {user.nickname?.[0] || user.username?.[0] || '?'}
                </div>
              )}
            </div>
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              className="absolute -bottom-1 -right-1 w-7 h-7 rounded-full bg-accent text-white text-xs grid place-items-center hover:bg-accent/90 disabled:opacity-50"
              title={t('mypage.changePhoto')}
            >
              {uploading ? '...' : '📷'}
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              onChange={handleImageUpload}
              className="hidden"
            />
          </div>

          {/* 프로필 정보 */}
          {!editing ? (
            <div className="flex-1 flex items-start justify-between gap-3">
              <div>
                <h2 className="text-lg font-medium">{user.nickname || user.username}</h2>
                <p className="text-sm text-slate-400 mt-1">{t('mypage.carNumberLabel')} · {user.car_number}</p>
                {user.is_staff && (
                  <span className="inline-block mt-1 px-2 py-0.5 text-xs bg-accent/20 text-accent rounded">
                    {t('mypage.admin')}
                  </span>
                )}
              </div>
              <button
                onClick={() => setEditing(true)}
                className="text-xs px-3 py-1.5 rounded-md border border-edge text-slate-300 hover:bg-slate2 hover:text-white"
              >
                ✎ {t('mypage.editProfile')}
              </button>
            </div>
          ) : (
            <form onSubmit={handleSaveProfile} className="flex-1 space-y-2">
              <div>
                <label className="text-xs text-slate-400 block mb-1">{t('mypage.nickname')}</label>
                <input
                  type="text"
                  value={editNickname}
                  onChange={(e) => setEditNickname(e.target.value)}
                  className="w-full px-3 py-1.5 bg-ink border border-edge rounded text-white text-sm focus:border-accent outline-none"
                />
              </div>
              <div>
                <label className="text-xs text-slate-400 block mb-1">{t('mypage.carNumber')}</label>
                <input
                  type="text"
                  value={editCarNumber}
                  onChange={(e) => setEditCarNumber(e.target.value)}
                  className="w-full px-3 py-1.5 bg-ink border border-edge rounded text-white text-sm focus:border-accent outline-none"
                />
              </div>
              {editError && (
                <p className="text-xs text-red-400">{editError}</p>
              )}
              <div className="flex gap-2 pt-1">
                <button
                  type="submit"
                  disabled={editSaving}
                  className="px-3 py-1.5 text-xs bg-accent text-white rounded hover:bg-accent/90 disabled:opacity-50"
                >
                  {editSaving ? t('mypage.saving') : t('mypage.save')}
                </button>
                <button
                  type="button"
                  onClick={handleCancelEdit}
                  disabled={editSaving}
                  className="px-3 py-1.5 text-xs border border-edge text-slate-300 rounded hover:bg-slate2"
                >
                  {t('mypage.cancel')}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>

      <div className="rounded-xl bg-slate1 border border-edge/40 shadow-soft p-6">
        <div className="flex items-baseline justify-between mb-4">
          <div>
            <h3 className="text-base font-medium">{t('mypage.weekdayExitTitle')}</h3>
            <p className="text-xs text-slate-400 mt-0.5">
              {t('mypage.weekdayExitSubtitle')}
            </p>
          </div>
          {busy && <span className="text-xs text-slate-500">{t('mypage.saving')}</span>}
        </div>

        <div className="space-y-2">
          {WEEKDAYS.map((wk) => (
            <div key={wk} className="flex items-center gap-3">
              <span className="w-20 text-sm text-slate-300">{t(`mypage.weekday.${wk}`)}</span>
              <input
                type="time"
                value={items[wk] || ''}
                onChange={(e) => save(wk, e.target.value)}
                className="px-3 py-1.5 rounded-md bg-ink border border-edge text-sm focus:border-accent outline-none"
              />
              {items[wk] && (
                <button
                  onClick={() => save(wk, '')}
                  className="text-xs text-slate-500 hover:text-bad"
                >
                  {t('mypage.clear')}
                </button>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
