import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import LanguageSwitcher from './LanguageSwitcher.jsx';

const NavBtn = ({ active, onClick, children, mobile = false }) => (
  <button
    onClick={onClick}
    className={`${
      mobile
        ? 'w-full text-left px-4 py-3 text-base'
        : 'px-3 py-1.5 text-sm'
    } rounded-md transition ${
      active
        ? 'bg-accent/15 text-accent'
        : 'text-slate-300 hover:text-white hover:bg-slate2'
    }`}
  >
    {children}
  </button>
);

export default function Header({ user, currentPage, onNavigate, onLogout }) {
  const { t } = useTranslation();
  const isLocal = !import.meta.env.VITE_API_BASE;
  const [menuOpen, setMenuOpen] = useState(false);

  // 페이지 이동 시 메뉴 자동 닫기
  const handleNav = (page) => {
    onNavigate(page);
    setMenuOpen(false);
  };

  // ESC 키로 메뉴 닫기
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && setMenuOpen(false);
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  return (
    <header className="border-b border-edge/40 bg-slate1/60 backdrop-blur sticky top-0 z-30">
      <div className="max-w-7xl mx-auto px-4 h-14 flex items-center gap-4 lg:gap-6">

        {/* ── 로고 ───────────────────────────────────── */}
        <button
          onClick={() => handleNav('dashboard')}
          className="flex items-center gap-2 group shrink-0"
        >
          <div className="w-8 h-8 rounded-md bg-accent/20 grid place-items-center text-accent font-bold">
            P
          </div>
          <span className="font-semibold tracking-tight hidden sm:inline">
            {t('nav.title')}
          </span>
          <span className="text-xs px-1.5 py-0.5 rounded bg-accent/10 text-accent border border-accent/30">
            v2
          </span>
        </button>

        {/* ── PC 네비게이션 (lg 이상에서만) ─────────── */}
        <nav className="hidden lg:flex items-center gap-1">
          <NavBtn active={currentPage === 'dashboard'} onClick={() => handleNav('dashboard')}>
            {t('nav.dashboard')}
          </NavBtn>
          <NavBtn active={currentPage === 'nearby'} onClick={() => handleNav('nearby')}>
            {t('nav.nearby')}
          </NavBtn>
          <NavBtn active={currentPage === 'notices'} onClick={() => handleNav('notices')}>
            {t('nav.notices')}
          </NavBtn>
          <NavBtn active={currentPage === 'board'} onClick={() => handleNav('board')}>
            {t('nav.board')}
          </NavBtn>
          <NavBtn active={currentPage === 'chat'} onClick={() => handleNav('chat')}>
            {t('nav.chat')}
          </NavBtn>
          {user && (
            <NavBtn active={currentPage === 'mypage'} onClick={() => handleNav('mypage')}>
              {t('nav.mypage')}
            </NavBtn>
          )}
        </nav>

        {/* ── 우측 영역 ─────────────────────────────── */}
        <div className="ml-auto flex items-center gap-2 sm:gap-3">
          <LanguageSwitcher />

          <span
            className={`hidden xl:inline-block text-[10px] tracking-wide px-2 py-0.5 rounded border ${
              isLocal
                ? 'bg-warn/10 text-warn border-warn/30'
                : 'bg-ok/10 text-ok border-ok/30'
            }`}
          >
            {isLocal ? t('nav.localDemo') : t('nav.production')}
          </span>

          {user ? (
            <>
              {/* 프로필 사진 + 이름 (이름은 sm 이상에서만) */}
              <div className="flex items-center gap-2">
                {user.profile_image ? (
                  <img
                    src={user.profile_image}
                    alt=""
                    className="w-7 h-7 rounded-full object-cover"
                  />
                ) : (
                  <div className="w-7 h-7 rounded-full bg-slate2 grid place-items-center text-xs text-slate-300">
                    {user.nickname?.[0] || user.username?.[0] || '?'}
                  </div>
                )}
                <span className="hidden sm:inline text-sm text-slate-300">
                  {user.nickname || user.username}
                  <span className="text-slate-500 ml-1.5">({user.car_number})</span>
                </span>
              </div>

              {/* 로그아웃 버튼 */}
              <button
                onClick={onLogout}
                className="text-sm px-3 py-1.5 rounded-md border border-edge hover:bg-slate2"
              >
                {t('nav.logout')}
              </button>
            </>
          ) : (
            <button
              onClick={() => handleNav('login')}
              className="text-sm px-3 py-1.5 rounded-md bg-accent hover:bg-accent/90 text-white"
            >
              {t('nav.login')}
            </button>
          )}

          {/* ── 햄버거 버튼 (lg 미만에서만) ──────────── */}
          <button
            onClick={() => setMenuOpen(!menuOpen)}
            className="lg:hidden p-2 rounded-md hover:bg-slate2 text-slate-300 hover:text-white transition"
            aria-label="메뉴 열기"
          >
            {menuOpen ? (
              // X 아이콘
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <line x1="18" y1="6" x2="6" y2="18"/>
                <line x1="6" y1="6" x2="18" y2="18"/>
              </svg>
            ) : (
              // 햄버거 아이콘
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <line x1="3" y1="6" x2="21" y2="6"/>
                <line x1="3" y1="12" x2="21" y2="12"/>
                <line x1="3" y1="18" x2="21" y2="18"/>
              </svg>
            )}
          </button>
        </div>
      </div>

      {/* ── 모바일 드롭다운 메뉴 ───────────────────── */}
      {menuOpen && (
        <>
          {/* 배경 오버레이 (클릭 시 닫힘) */}
          <div
            className="lg:hidden fixed inset-0 top-14 bg-black/40 z-20"
            onClick={() => setMenuOpen(false)}
          />
          {/* 메뉴 패널 */}
          <nav className="lg:hidden absolute left-0 right-0 top-14 bg-slate1 border-b border-edge/40 shadow-lg z-30">
            <div className="max-w-7xl mx-auto px-4 py-3 flex flex-col gap-1">
              <NavBtn mobile active={currentPage === 'dashboard'} onClick={() => handleNav('dashboard')}>
                🏠 {t('nav.dashboard')}
              </NavBtn>
              <NavBtn mobile active={currentPage === 'nearby'} onClick={() => handleNav('nearby')}>
                📍 {t('nav.nearby')}
              </NavBtn>
              <NavBtn mobile active={currentPage === 'notices'} onClick={() => handleNav('notices')}>
                📢 {t('nav.notices')}
              </NavBtn>
              <NavBtn mobile active={currentPage === 'board'} onClick={() => handleNav('board')}>
                💬 {t('nav.board')}
              </NavBtn>
              <NavBtn mobile active={currentPage === 'chat'} onClick={() => handleNav('chat')}>
                💭 {t('nav.chat')}
              </NavBtn>
              {user && (
                <NavBtn mobile active={currentPage === 'mypage'} onClick={() => handleNav('mypage')}>
                  👤 {t('nav.mypage')}
                </NavBtn>
              )}
            </div>
          </nav>
        </>
      )}
    </header>
  );
}