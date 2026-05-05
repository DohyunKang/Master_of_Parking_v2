// 백엔드와 같은 도메인이면 빈 문자열, 다른 호스트면 절대 URL.
const BASE = import.meta.env.VITE_API_BASE || '';

async function request(path, { method = 'GET', body, ...rest } = {}) {
  const opts = {
    method,
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    ...rest,
  };
  if (body !== undefined) opts.body = JSON.stringify(body);
  const res = await fetch(BASE + path, opts);
  if (!res.ok) {
    let detail = '';
    try { detail = (await res.json()).error || ''; } catch {}
    throw new Error(`HTTP ${res.status} ${detail}`);
  }
  return res.json();
}

async function requestFormData(path, formData) {
  const res = await fetch(BASE + path, {
    method: 'POST',
    credentials: 'include',
    body: formData,
  });
  if (!res.ok) {
    let detail = '';
    try { detail = (await res.json()).error || ''; } catch {}
    throw new Error(`HTTP ${res.status} ${detail}`);
  }
  return res.json();
}

export const api = {
  // 통합 상태
  getState:        () => request('/api/parking/state/'),
  getCurrentFrame: () => request('/api/parking/current-frame/'),

  // 데모 컨트롤
  demoStep:    (forward = true) => request('/api/parking/demo/step/',  { method: 'POST', body: { forward } }),
  demoReset:   ()               => request('/api/parking/demo/reset/', { method: 'POST', body: {} }),
  setDemoMode: (mode)           => request('/api/parking/demo/mode/',  { method: 'POST', body: { mode } }),

  // 인증
  login:  (payload) => request('/api/accounts/login/',  { method: 'POST', body: payload }),
  signup: (payload) => request('/api/accounts/signup/', { method: 'POST', body: payload }),
  logout: ()        => request('/api/accounts/logout/', { method: 'POST', body: {} }),
  me:     ()        => request('/api/accounts/me/'),
  updateProfile: (nickname, car_number) => request('/api/accounts/update-profile/', { method: 'POST', body: { nickname, car_number } }),
  uploadProfileImage: (file) => {
    const fd = new FormData();
    fd.append('image', file);
    return requestFormData('/api/accounts/upload-profile-image/', fd);
  },

  // 출차 시간 설정
  myTimesets:    ()                        => request('/api/timeset/me/'),
  upsertTimeset: (weekday, exit_time)      => request('/api/timeset/upsert/', { method: 'POST', body: { weekday, exit_time } }),

  // 공지사항
  listNotices:  ()                                  => request('/api/community/notices/'),
  createNotice: (title, content, is_important=false) => request('/api/community/notices/create/', { method: 'POST', body: { title, content, is_important } }),
  deleteNotice: (id)                                => request(`/api/community/notices/${id}/delete/`, { method: 'DELETE' }),

  // 자유게시판
  listPosts:   ()                  => request('/api/community/posts/'),
  getPost:     (id)                => request(`/api/community/posts/${id}/`),
  createPost:  (title, content)    => request('/api/community/posts/create/', { method: 'POST', body: { title, content } }),
  deletePost:  (id)                => request(`/api/community/posts/${id}/delete/`, { method: 'DELETE' }),
  
  // 댓글
  createComment: (postId, content) => request(`/api/community/posts/${postId}/comments/`, { method: 'POST', body: { content } }),
  deleteComment: (id)              => request(`/api/community/comments/${id}/delete/`, { method: 'DELETE' }),

  // 채팅
  listMessages: (since=null) => request(`/api/chat/messages/${since ? `?since=${since}` : ''}`),
  sendMessage:  (content)    => request('/api/chat/send/', { method: 'POST', body: { content } }),
};

export function frameUrl(path) {
  if (!path) return null;
  if (path.startsWith('http')) return path;
  return BASE + path;
}
