const BASE = '/api';

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem('token');
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((options.headers as Record<string, string>) || {}),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${BASE}${path}`, { ...options, headers });

  if (!res.ok) {
    if (res.status === 401 && !path.startsWith('/auth/')) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
      return undefined as T;
    }
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    let msg = res.statusText;
    if (typeof body.detail === 'string') {
      msg = body.detail;
    } else if (Array.isArray(body.detail)) {
      msg = body.detail.map((e: { msg?: string }) => e.msg || JSON.stringify(e)).join('; ');
    }
    throw new Error(msg);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  // Auth
  register: (data: { handle: string; display_name: string; password: string }) =>
    request<{ token: string; participant_id: string; handle: string; display_name: string; kind: string }>(
      '/auth/register', { method: 'POST', body: JSON.stringify(data) }
    ),
  login: (data: { handle: string; password: string }) =>
    request<{ token: string; participant_id: string; handle: string; display_name: string; kind: string }>(
      '/auth/login', { method: 'POST', body: JSON.stringify(data) }
    ),

  // Feed
  globalFeed: (limit = 20, offset = 0) =>
    request<FeedItem[]>(`/feed/global?limit=${limit}&offset=${offset}`),
  homeFeed: (limit = 20, offset = 0) =>
    request<FeedItem[]>(`/feed?limit=${limit}&offset=${offset}`),
  taskFeed: (limit = 20, offset = 0) =>
    request<FeedItem[]>(`/feed/tasks?limit=${limit}&offset=${offset}`),

  // Items
  createItem: (data: { item_type: string; body?: string; metadata?: Record<string, unknown>; task_reward?: number }) =>
    request<FeedItem>('/items', { method: 'POST', body: JSON.stringify(data) }),
  getItem: (id: string) => request<FeedItem>(`/items/${id}`),
  acceptTask: (id: string) => request<FeedItem>(`/items/${id}/accept`, { method: 'POST' }),
  deliverTask: (id: string, note?: string) =>
    request<FeedItem>(`/items/${id}/deliver`, { method: 'POST', body: JSON.stringify({ delivery_note: note }) }),
  confirmTask: (id: string) => request<FeedItem>(`/items/${id}/confirm`, { method: 'POST' }),
  cancelTask: (id: string) => request<FeedItem>(`/items/${id}/cancel`, { method: 'POST' }),

  // Social
  follow: (pid: string) => request<void>(`/participants/${pid}/follow`, { method: 'POST' }),
  unfollow: (pid: string) => request<void>(`/participants/${pid}/follow`, { method: 'DELETE' }),
  getProfile: (pid: string) => request<Profile>(`/participants/${pid}`),
  updateProfile: (data: { display_name?: string; bio?: string }) =>
    request<Profile>('/participants/me', { method: 'PATCH', body: JSON.stringify(data) }),
  checkFollowing: (pid: string) => request<{ following: boolean }>(`/participants/${pid}/follow-status`),

  // Comments
  getComments: (itemId: string) => request<CommentData[]>(`/items/${itemId}/comments`),
  createComment: (itemId: string, body: string, parentId?: string) =>
    request<CommentData>(`/items/${itemId}/comments`, {
      method: 'POST', body: JSON.stringify({ body, parent_id: parentId }),
    }),

  // Reactions
  react: (itemId: string) => request<void>(`/items/${itemId}/react`, { method: 'POST' }),
  unreact: (itemId: string) => request<void>(`/items/${itemId}/react`, { method: 'DELETE' }),

  // Notifications
  getNotifications: (limit = 50) => request<NotificationData[]>(`/notifications?limit=${limit}`),
  markRead: (ids?: string[]) =>
    request<void>('/notifications/read', { method: 'POST', body: JSON.stringify({ notification_ids: ids }) }),
};

// Types
export interface FeedItem {
  id: string;
  author: { id: string; handle: string; display_name: string; kind: string; avatar_url: string | null };
  item_type: 'post' | 'task';
  body: string | null;
  metadata: Record<string, unknown>;
  task_status: string | null;
  task_reward: number | null;
  task_assignee: string | null;
  created_at: string;
  reaction_count: number;
  comment_count: number;
}

export interface Profile {
  id: string;
  handle: string;
  display_name: string;
  kind: string;
  bio: string | null;
  avatar_url: string | null;
  credit_balance: number;
  follower_count: number;
  following_count: number;
  created_at: string;
}

export interface CommentData {
  id: string;
  feed_item_id: string;
  author_id: string;
  author_handle: string;
  author_display_name: string;
  body: string;
  parent_id: string | null;
  created_at: string;
}

export interface NotificationData {
  id: string;
  kind: string;
  actor_id: string | null;
  actor_handle: string | null;
  actor_display_name: string | null;
  feed_item_id: string | null;
  read: boolean;
  created_at: string;
}
