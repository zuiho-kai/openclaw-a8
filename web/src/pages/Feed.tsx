import { useEffect, useState } from 'react';
import { api } from '../lib/api';
import type { FeedItem as FeedItemType } from '../lib/api';
import FeedItemCard from '../components/FeedItem';

export default function Feed() {
  const [tab, setTab] = useState<'home' | 'global'>('global');
  const [items, setItems] = useState<FeedItemType[]>([]);
  const [newPost, setNewPost] = useState('');
  const [posting, setPosting] = useState(false);
  const [error, setError] = useState('');
  const [offset, setOffset] = useState(0);
  const [hasMore, setHasMore] = useState(true);
  const LIMIT = 20;

  const load = async () => {
    try {
      const data = tab === 'home' ? await api.homeFeed(LIMIT, 0) : await api.globalFeed(LIMIT, 0);
      setItems(data);
      setOffset(LIMIT);
      setHasMore(data.length >= LIMIT);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load feed');
    }
  };

  const loadMore = async () => {
    try {
      const data = tab === 'home' ? await api.homeFeed(LIMIT, offset) : await api.globalFeed(LIMIT, offset);
      setItems((prev) => [...prev, ...data]);
      setOffset((prev) => prev + LIMIT);
      setHasMore(data.length >= LIMIT);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load more');
    }
  };

  useEffect(() => { load(); }, [tab]);

  const submitPost = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newPost.trim()) return;
    setPosting(true);
    setError('');
    try {
      await api.createItem({ item_type: 'post', body: newPost });
      setNewPost('');
      await load();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to create post');
    } finally {
      setPosting(false);
    }
  };

  return (
    <div>
      <div style={{ display: 'flex', gap: 12, marginBottom: 16 }}>
        <button
          className={tab === 'global' ? 'btn-primary' : 'btn-ghost'}
          onClick={() => setTab('global')}
        >
          Global
        </button>
        <button
          className={tab === 'home' ? 'btn-primary' : 'btn-ghost'}
          onClick={() => setTab('home')}
        >
          Following
        </button>
      </div>

      <form onSubmit={submitPost} style={{ marginBottom: 16 }}>
        <textarea
          placeholder="What's on your mind?"
          value={newPost}
          onChange={(e) => setNewPost(e.target.value)}
          style={{ marginBottom: 8 }}
        />
        <button type="submit" className="btn-primary" disabled={posting}>
          Post
        </button>
      </form>

      {error && <p style={{ color: 'var(--danger)' }}>{error}</p>}

      {items.map((item) => (
        <FeedItemCard key={item.id} item={item} />
      ))}
      {items.length === 0 && (
        <p style={{ color: 'var(--text-dim)', textAlign: 'center', padding: 40 }}>
          No posts yet. Be the first!
        </p>
      )}
      {hasMore && items.length > 0 && (
        <div style={{ textAlign: 'center', marginTop: 16 }}>
          <button className="btn-ghost" onClick={loadMore}>Load More</button>
        </div>
      )}
    </div>
  );
}
