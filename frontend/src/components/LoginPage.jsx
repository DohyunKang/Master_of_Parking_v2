import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { api } from '../api.js';
import { changeLanguage } from '../i18n';

export default function LoginPage({ onLoggedIn }) {
  const { t } = useTranslation();
  
  const [mode, setMode] = useState('login'); // 'login' | 'signup'
  const [loginType, setLoginType] = useState('username');
  
  // 로그인 필드
  const [username, setUsername] = useState('');
  const [carNumber, setCarNumber] = useState('');
  const [password, setPassword] = useState('demo1234');
  
  // 회원가입 필드
  const [signupUsername, setSignupUsername] = useState('');
  const [signupPassword, setSignupPassword] = useState('');
  const [signupNickname, setSignupNickname] = useState('');
  const [signupCarNumber, setSignupCarNumber] = useState('');
  const [signupCountry, setSignupCountry] = useState('KR');
  
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const handleLogin = async (e) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const payload = loginType === 'username'
        ? { username, password }
        : { car_number: carNumber, password };
      const r = await api.login(payload);
      onLoggedIn(r.user);
    } catch (err) {
      setError(t('login.failed'));
    } finally {
      setBusy(false);
    }
  };

  const handleSignup = async (e) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const r = await api.signup({
        username: signupUsername,
        password: signupPassword,
        nickname: signupNickname,
        car_number: signupCarNumber,
      });
      
      // 선택한 국가에 따라 언어 자동 변경
      const countryToLang = { KR: 'ko', JP: 'ja', US: 'en' };
      const targetLang = countryToLang[signupCountry] || 'ko';
      changeLanguage(targetLang);
      
      onLoggedIn(r.user);
    } catch (err) {
      const msg = err.message.replace(/^HTTP \d+ /, '');
      setError(msg || t('common.error'));
    } finally {
      setBusy(false);
    }
  };

  const handleOAuthClick = () => {
    alert(t('login.oauthNotConfigured'));
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-md p-6 rounded-xl bg-slate1/80 border border-edge/40 shadow-soft">
        <h1 className="text-2xl font-bold mb-1">
          {mode === 'login' ? t('login.title') : t('signup.title')}
        </h1>
        <p className="text-sm text-slate-400 mb-6">
          {mode === 'login' ? t('login.subtitle') : t('signup.subtitle')}
        </p>

        {mode === 'login' ? (
          <form onSubmit={handleLogin} className="space-y-3">
            {/* 로그인 타입 토글 */}
            <div className="flex gap-1 mb-3 bg-slate2/50 p-1 rounded-md">
              <button
                type="button"
                onClick={() => setLoginType('username')}
                className={`flex-1 py-2 text-sm rounded ${loginType === 'username' ? 'bg-accent/20 text-accent' : 'text-slate-400'}`}
              >
                {t('login.typeUsername')}
              </button>
              <button
                type="button"
                onClick={() => setLoginType('car_number')}
                className={`flex-1 py-2 text-sm rounded ${loginType === 'car_number' ? 'bg-accent/20 text-accent' : 'text-slate-400'}`}
              >
                {t('login.typeCarNumber')}
              </button>
            </div>

            {loginType === 'username' ? (
              <input
                type="text"
                placeholder={t('login.placeholderUsername')}
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full px-3 py-2 bg-ink border border-edge rounded-md text-white focus:border-accent outline-none"
                autoFocus
              />
            ) : (
              <input
                type="text"
                placeholder={t('login.placeholderCarNumber')}
                value={carNumber}
                onChange={(e) => setCarNumber(e.target.value)}
                className="w-full px-3 py-2 bg-ink border border-edge rounded-md text-white focus:border-accent outline-none"
                autoFocus
              />
            )}

            <input
              type="password"
              placeholder={t('login.placeholderPassword')}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2 bg-ink border border-edge rounded-md text-white focus:border-accent outline-none"
            />

            {error && (
              <p className="text-sm text-red-400">{error}</p>
            )}

            <button
              type="submit"
              disabled={busy}
              className="w-full py-2.5 bg-accent text-white rounded-md hover:bg-accent/90 disabled:opacity-50 font-medium"
            >
              {busy ? t('login.buttonLoading') : t('login.button')}
            </button>

            <div className="relative my-4">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-edge/40"></div>
              </div>
              <div className="relative flex justify-center text-xs">
                <span className="px-2 bg-slate1 text-slate-500">{t('login.or')}</span>
              </div>
            </div>

            {/* 카카오/구글 - 클릭하면 OAuth 미설정 알림 */}
            <button
              type="button"
              onClick={handleOAuthClick}
              className="w-full py-2.5 bg-yellow-500/80 hover:bg-yellow-500 text-slate-900 rounded-md font-medium text-sm transition"
            >
              {t('login.kakao')}
            </button>
            <button
              type="button"
              onClick={handleOAuthClick}
              className="w-full py-2.5 bg-white/90 hover:bg-white text-slate-900 rounded-md font-medium text-sm transition"
            >
              {t('login.google')}
            </button>

            <div className="pt-3 mt-2 border-t border-edge/40 text-center">
              <button
                type="button"
                onClick={() => { setMode('signup'); setError(null); }}
                className="text-sm text-accent hover:underline"
              >
                {t('login.noAccount')} {t('login.signupLink')}
              </button>
            </div>
          </form>
        ) : (
          <form onSubmit={handleSignup} className="space-y-3">
            <div>
              <label className="text-xs text-slate-400 mb-1 block">{t('signup.username')} *</label>
              <input
                type="text"
                placeholder={t('signup.usernameHint')}
                value={signupUsername}
                onChange={(e) => setSignupUsername(e.target.value)}
                className="w-full px-3 py-2 bg-ink border border-edge rounded-md text-white focus:border-accent outline-none"
                autoFocus
              />
            </div>

            <div>
              <label className="text-xs text-slate-400 mb-1 block">{t('signup.password')} *</label>
              <input
                type="password"
                placeholder={t('signup.passwordHint')}
                value={signupPassword}
                onChange={(e) => setSignupPassword(e.target.value)}
                className="w-full px-3 py-2 bg-ink border border-edge rounded-md text-white focus:border-accent outline-none"
              />
            </div>

            <div>
              <label className="text-xs text-slate-400 mb-1 block">{t('signup.nickname')}</label>
              <input
                type="text"
                placeholder={t('signup.nicknameHint')}
                value={signupNickname}
                onChange={(e) => setSignupNickname(e.target.value)}
                className="w-full px-3 py-2 bg-ink border border-edge rounded-md text-white focus:border-accent outline-none"
              />
            </div>

            <div>
              <label className="text-xs text-slate-400 mb-1 block">{t('signup.carNumber')} *</label>
              <input
                type="text"
                placeholder={t('signup.carNumberHint')}
                value={signupCarNumber}
                onChange={(e) => setSignupCarNumber(e.target.value)}
                className="w-full px-3 py-2 bg-ink border border-edge rounded-md text-white focus:border-accent outline-none"
              />
            </div>

            <div>
              <label className="text-xs text-slate-400 mb-1 block">{t('signup.country')} *</label>
              <select
                value={signupCountry}
                onChange={(e) => setSignupCountry(e.target.value)}
                className="w-full px-3 py-2 bg-ink border border-edge rounded-md text-white focus:border-accent outline-none"
              >
                <option value="KR">{t('countries.KR')}</option>
                <option value="JP">{t('countries.JP')}</option>
                <option value="US">{t('countries.US')}</option>
              </select>
              <p className="text-xs text-slate-500 mt-1">
                {/* 국가 선택 시 자동으로 UI 언어 전환 안내 */}
                ⓘ {t('language.select')}
              </p>
            </div>

            {error && (
              <p className="text-sm text-red-400">{error}</p>
            )}

            <button
              type="submit"
              disabled={busy}
              className="w-full py-2.5 bg-accent text-white rounded-md hover:bg-accent/90 disabled:opacity-50 font-medium"
            >
              {busy ? t('signup.buttonLoading') : t('signup.button')}
            </button>

            <div className="pt-3 mt-2 border-t border-edge/40 text-center">
              <button
                type="button"
                onClick={() => { setMode('login'); setError(null); }}
                className="text-sm text-accent hover:underline"
              >
                {t('signup.haveAccount')} {t('signup.loginLink')}
              </button>
            </div>
          </form>
        )}

        {mode === 'login' && (
          <div className="mt-4 text-xs text-slate-500 font-mono">
            {t('login.demoAccounts')}: <code>resident1 ~ resident6</code> / <code>demo1234</code>
          </div>
        )}
      </div>
    </div>
  );
}
