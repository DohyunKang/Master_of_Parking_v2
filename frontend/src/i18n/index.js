/**
 * i18n 다국어 설정
 * - 한국어 (ko)
 * - 일본어 (ja)
 * - 영어 (en)
 * 
 * react-i18next 라이브러리 사용
 * 사용법: const { t } = useTranslation();  t('login.title')
 */
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import LanguageDetector from 'i18next-browser-languagedetector';

import ko from './locales/ko.js';
import ja from './locales/ja.js';
import en from './locales/en.js';

i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources: {
      ko: { translation: ko },
      ja: { translation: ja },
      en: { translation: en },
    },
    fallbackLng: 'ko',
    interpolation: {
      escapeValue: false,
    },
    detection: {
      order: ['localStorage', 'navigator'],
      caches: ['localStorage'],
    },
  });

export default i18n;

// 언어 변경 헬퍼
export function changeLanguage(lng) {
  i18n.changeLanguage(lng);
  localStorage.setItem('i18nextLng', lng);
}

// 현재 언어
export function getCurrentLanguage() {
  return i18n.language || 'ko';
}

// 지원 언어 목록
export const SUPPORTED_LANGUAGES = [
  { code: 'ko', label: '한국어', flag: '🇰🇷' },
  { code: 'ja', label: '日本語', flag: '🇯🇵' },
  { code: 'en', label: 'English', flag: '🇺🇸' },
];
