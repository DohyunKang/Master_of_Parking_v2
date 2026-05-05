import React, { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { api } from '../api.js';

export default function ChatPage({ user }) {
  const { t, i18n } = useTranslation();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(true);
  const messagesEndRef = useRef(null);
  const pollIntervalRef = useRef(null);

  const localeMap = { ko: 'ko-KR', ja: 'ja-JP', en: 'en-US' };
  const locale = localeMap[i18n.language] || 'ko-KR';

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadMessages = async (since = null) => {
    try {
      const r = await api.listMessages(since);
      if (since) {
        // 증분: 새 메시지만 추가
        if (r.messages && r.messages.length > 0) {
          setMessages((prev) => [...prev, ...r.messages]);
        }
      } else {
        // 초기 로드
        setMessages(r.messages || []);
      }
    } catch (e) {
      console.error('Failed to load messages:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMessages();

    // 폴링 (2초마다 새 메시지 확인)
    pollIntervalRef.current = setInterval(() => {
      setMessages((current) => {
        const lastId = current.length > 0 ? current[current.length - 1].id : null;
        loadMessages(lastId);
        return current;
      });
    }, 2000);

    return () => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
      }
    };
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;
    try {
      const r = await api.sendMessage(input);
      setMessages((prev) => [...prev, r.message]);
      setInput('');
    } catch (e) {
      alert(t('chat.sendFailed') + ': ' + e.message);
    }
  };

  const formatTime = (isoString) => {
    const d = new Date(isoString);
    const now = new Date();
    const isToday = d.toDateString() === now.toDateString();
    if (isToday) {
      return d.toLocaleTimeString(locale, { hour: '2-digit', minute: '2-digit' });
    }
    return d.toLocaleDateString(locale, { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  };

  return (
    <div className="max-w-3xl mx-auto px-4 py-6 flex flex-col" style={{ height: 'calc(100vh - 140px)' }}>
      <div className="mb-4">
        <h1 className="text-2xl font-bold text-white">{t('chat.title')}</h1>
        <p className="text-sm text-slate-400 mt-1">
          {t('chat.subtitle')}
          <span className="ml-2 text-xs text-slate-500">{t('chat.autoRefresh')}</span>
        </p>
      </div>

      <div className="flex-1 overflow-y-auto p-4 bg-slate1/30 rounded-lg border border-edge/40 mb-3">
        {loading ? (
          <div className="text-center text-slate-400 py-8">{t('common.loading')}</div>
        ) : messages.length === 0 ? (
          <div className="text-center text-slate-500 py-8">
            {t('chat.empty')}
          </div>
        ) : (
          <div className="space-y-3">
            {messages.map((msg) => {
              const isMine = msg.author?.id === user?.id;
              return (
                <div
                  key={msg.id}
                  className={`flex ${isMine ? 'justify-end' : 'justify-start'}`}
                >
                  <div className={`max-w-[70%] ${isMine ? 'order-2' : 'order-1'}`}>
                    {!isMine && (
                      <div className="flex items-center gap-2 mb-1">
                        {msg.author?.profile_image ? (
                          <img
                            src={msg.author.profile_image}
                            alt=""
                            className="w-6 h-6 rounded-full object-cover"
                          />
                        ) : (
                          <div className="w-6 h-6 rounded-full bg-slate2 grid place-items-center text-xs text-slate-300">
                            {msg.author?.nickname?.[0] || '?'}
                          </div>
                        )}
                        <span className="text-xs text-slate-400">
                          {msg.author?.nickname}
                        </span>
                      </div>
                    )}
                    <div
                      className={`px-3 py-2 rounded-lg ${
                        isMine
                          ? 'bg-accent text-white'
                          : 'bg-slate2 text-slate-100'
                      }`}
                    >
                      <p className="text-sm whitespace-pre-wrap break-words">{msg.content}</p>
                    </div>
                    <p className={`text-[10px] text-slate-500 mt-1 ${isMine ? 'text-right' : ''}`}>
                      {formatTime(msg.created_at)}
                    </p>
                  </div>
                </div>
              );
            })}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      <form onSubmit={handleSend} className="flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={t('chat.placeholder')}
          maxLength={500}
          className="flex-1 px-4 py-2 bg-slate2 border border-edge/40 rounded-lg text-white"
        />
        <button
          type="submit"
          disabled={!input.trim()}
          className="px-6 py-2 bg-accent text-white rounded-lg hover:bg-accent/90 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {t('chat.send')}
        </button>
      </form>
    </div>
  );
}
