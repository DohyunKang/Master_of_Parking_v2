import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { api } from '../api.js';

export default function BoardPage({ user }) {
  const { t, i18n } = useTranslation();
  const [posts, setPosts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [selectedPost, setSelectedPost] = useState(null);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');

  const localeMap = { ko: 'ko-KR', ja: 'ja-JP', en: 'en-US' };
  const locale = localeMap[i18n.language] || 'ko-KR';

  const loadPosts = async () => {
    setLoading(true);
    try {
      const r = await api.listPosts();
      setPosts(r.posts);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPosts();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!title.trim() || !content.trim()) {
      alert(t('board.inputRequired'));
      return;
    }
    try {
      await api.createPost(title, content);
      setTitle('');
      setContent('');
      setShowForm(false);
      loadPosts();
    } catch (e) {
      alert(t('board.createFailed') + ': ' + e.message);
    }
  };

  const handleSelectPost = async (postId) => {
    try {
      const r = await api.getPost(postId);
      setSelectedPost(r.post);
    } catch (e) {
      alert(e.message);
    }
  };

  const handleDelete = async (id) => {
    if (!confirm(t('board.deleteConfirm'))) return;
    try {
      await api.deletePost(id);
      setSelectedPost(null);
      loadPosts();
    } catch (e) {
      alert(e.message);
    }
  };

  // 상세 보기
  if (selectedPost) {
    return <PostDetail post={selectedPost} user={user} locale={locale} onBack={() => { setSelectedPost(null); loadPosts(); }} onDelete={handleDelete} reload={() => handleSelectPost(selectedPost.id)} />;
  }

  return (
    <div className="max-w-4xl mx-auto px-4 py-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white">{t('board.title')}</h1>
          <p className="text-sm text-slate-400 mt-1">{t('board.subtitle')}</p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="px-4 py-2 bg-accent text-white rounded-md hover:bg-accent/90 text-sm"
        >
          {showForm ? t('board.cancel') : t('board.write')}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleCreate} className="mb-6 p-4 bg-slate1/50 rounded-lg border border-edge/40">
          <input
            type="text"
            placeholder={t('board.placeholderTitle')}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full px-3 py-2 mb-2 bg-slate2 border border-edge/40 rounded text-white"
          />
          <textarea
            placeholder={t('board.placeholderContent')}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            rows="6"
            className="w-full px-3 py-2 mb-3 bg-slate2 border border-edge/40 rounded text-white"
          />
          <button type="submit" className="px-4 py-2 bg-accent text-white rounded-md hover:bg-accent/90">
            {t('board.submit')}
          </button>
        </form>
      )}

      {loading ? (
        <div className="p-8 text-center text-slate-400">{t('common.loading')}</div>
      ) : (
        <div className="space-y-2">
          {posts.length === 0 ? (
            <div className="p-8 text-center text-slate-500 bg-slate1/30 rounded-lg">
              {t('board.empty')}
            </div>
          ) : (
            posts.map((post) => (
              <button
                key={post.id}
                onClick={() => handleSelectPost(post.id)}
                className="w-full text-left p-4 rounded-lg bg-slate1/40 border border-edge/40 hover:bg-slate1/60 transition"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex-1 min-w-0">
                    <h3 className="font-bold text-white truncate">{post.title}</h3>
                    <p className="text-sm text-slate-400 mt-1 line-clamp-2">{post.content}</p>
                    <div className="flex items-center gap-2 mt-2 text-xs text-slate-500">
                      <span>{post.author?.nickname}</span>
                      <span>·</span>
                      <span>{new Date(post.created_at).toLocaleString(locale, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}</span>
                      <span>·</span>
                      <span>{t('board.views')} {post.views}</span>
                      <span>·</span>
                      <span>{t('board.comments')} {post.comment_count}</span>
                    </div>
                  </div>
                </div>
              </button>
            ))
          )}
        </div>
      )}
    </div>
  );
}


function PostDetail({ post, user, locale, onBack, onDelete, reload }) {
  const { t } = useTranslation();
  const [comment, setComment] = useState('');

  const canDelete = post.author?.id === user?.id || user?.is_staff;

  const handleSubmitComment = async (e) => {
    e.preventDefault();
    if (!comment.trim()) return;
    try {
      await api.createComment(post.id, comment);
      setComment('');
      reload();
    } catch (e) {
      alert(e.message);
    }
  };

  const handleDeleteComment = async (id) => {
    if (!confirm(t('board.deleteCommentConfirm'))) return;
    try {
      await api.deleteComment(id);
      reload();
    } catch (e) {
      alert(e.message);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-6">
      <button onClick={onBack} className="mb-4 text-sm text-slate-400 hover:text-white">
        {t('board.backToList')}
      </button>

      <div className="p-6 bg-slate1/40 border border-edge/40 rounded-lg mb-4">
        <div className="flex items-start justify-between gap-3 mb-4">
          <h1 className="text-xl font-bold text-white">{post.title}</h1>
          {canDelete && (
            <button
              onClick={() => onDelete(post.id)}
              className="text-xs text-red-400 hover:text-red-300"
            >
              {t('board.delete')}
            </button>
          )}
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-500 mb-4">
          <span>{post.author?.nickname}</span>
          <span>·</span>
          <span>{new Date(post.created_at).toLocaleString(locale)}</span>
          <span>·</span>
          <span>{t('board.views')} {post.views}</span>
        </div>
        <p className="text-slate-200 whitespace-pre-wrap">{post.content}</p>
      </div>

      {/* 댓글 */}
      <div className="p-4 bg-slate1/30 border border-edge/40 rounded-lg">
        <h3 className="text-sm font-bold text-white mb-3">
          {t('board.comments')} {post.comments?.length || 0}
        </h3>

        {post.comments && post.comments.length > 0 && (
          <div className="space-y-2 mb-4">
            {post.comments.map((c) => (
              <div key={c.id} className="p-3 bg-slate2/50 rounded">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1">
                    <div className="text-xs text-slate-400 mb-1">
                      <span className="font-medium text-slate-300">{c.author?.nickname}</span>
                      <span className="ml-2">{new Date(c.created_at).toLocaleString(locale, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}</span>
                    </div>
                    <p className="text-sm text-slate-200">{c.content}</p>
                  </div>
                  {(c.author?.id === user?.id || user?.is_staff) && (
                    <button
                      onClick={() => handleDeleteComment(c.id)}
                      className="text-xs text-red-400 hover:text-red-300"
                    >
                      {t('board.delete')}
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        <form onSubmit={handleSubmitComment} className="flex gap-2">
          <input
            type="text"
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            placeholder={t('board.placeholderComment')}
            className="flex-1 px-3 py-2 bg-slate2 border border-edge/40 rounded text-white text-sm"
          />
          <button type="submit" className="px-4 py-2 bg-accent text-white rounded text-sm hover:bg-accent/90">
            {t('board.submit')}
          </button>
        </form>
      </div>
    </div>
  );
}
