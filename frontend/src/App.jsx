import React, { useEffect, useState, useCallback } from 'react';
import { api } from './api.js';
import Header from './components/Header.jsx';
import Dashboard from './components/Dashboard.jsx';
import LoginPage from './components/LoginPage.jsx';
import NearbyParkingPage from './components/NearbyParkingPage.jsx';
import MyPage from './components/MyPage.jsx';
import NoticesPage from './components/NoticesPage.jsx';
import BoardPage from './components/BoardPage.jsx';
import ChatPage from './components/ChatPage.jsx';

export default function App() {
  const [user, setUser] = useState(null);
  const [page, setPage] = useState('dashboard');
  const [bootError, setBootError] = useState(null);

  const refreshUser = useCallback(async () => {
    try {
      const r = await api.me();
      setUser(r.user);
    } catch (e) {
      setBootError(e.message);
    }
  }, []);

  useEffect(() => { refreshUser(); }, [refreshUser]);

  const onLoggedIn = (u) => { setUser(u); setPage('dashboard'); };
  const onLogout = async () => { await api.logout(); setUser(null); setPage('login'); };
  const onUserUpdate = (u) => { setUser(u); };

  // 로그인 안 했으면 무조건 로그인 화면
  let body;
  if (!user) {
    body = <LoginPage onLoggedIn={onLoggedIn} />;
  } else if (page === 'nearby') {
    body = <NearbyParkingPage />;
  } else if (page === 'mypage') {
    body = <MyPage user={user} onUserUpdate={onUserUpdate} />;
  } else if (page === 'notices') {
    body = <NoticesPage user={user} />;
  } else if (page === 'board') {
    body = <BoardPage user={user} />;
  } else if (page === 'chat') {
    body = <ChatPage user={user} />;
  } else {
    body = <Dashboard user={user} />;
  }

  return (
    <div className="min-h-screen flex flex-col">
      <Header
        user={user}
        currentPage={page}
        onNavigate={setPage}
        onLogout={onLogout}
      />
      {bootError && (
        <div className="mx-auto mt-4 px-4 py-2 text-sm text-bad bg-bad/10 border border-bad/30 rounded-md">
          백엔드 연결 실패: {bootError}
        </div>
      )}
      <main className="flex-1 w-full">
        {body}
      </main>
      <footer className="text-center text-xs text-slate-500 py-6 border-t border-edge/40">
        © 2024 한이음 빌라 · Smart Parking · Demo Build
      </footer>
    </div>
  );
}
