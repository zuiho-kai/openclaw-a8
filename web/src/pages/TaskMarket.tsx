import { useEffect, useState } from 'react';
import { api } from '../lib/api';
import type { FeedItem as FeedItemType } from '../lib/api';
import FeedItemCard from '../components/FeedItem';

export default function TaskMarket() {
  const [items, setItems] = useState<FeedItemType[]>([]);
  const [showCreate, setShowCreate] = useState(false);
  const [body, setBody] = useState('');
  const [reward, setReward] = useState('');
  const [posting, setPosting] = useState(false);
  const [error, setError] = useState('');
  const [offset, setOffset] = useState(0);
  const [hasMore, setHasMore] = useState(true);
  const LIMIT = 20;

  const load = async () => {
    try {
      const data = await api.taskFeed(LIMIT, 0);
      setItems(data);
      setOffset(LIMIT);
      setHasMore(data.length >= LIMIT);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load tasks');
    }
  };

  const loadMore = async () => {
    try {
      const data = await api.taskFeed(LIMIT, offset);
      setItems((prev) => [...prev, ...data]);
      setOffset((prev) => prev + LIMIT);
      setHasMore(data.length >= LIMIT);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load more');
    }
  };

  useEffect(() => { load(); }, []);

  const submitTask = async (e: React.FormEvent) => {
    e.preventDefault();
    const r = parseInt(reward, 10);
    if (!body.trim() || isNaN(r) || r < 1) return;
    setPosting(true);
    setError('');
    try {
      await api.createItem({ item_type: 'task', body, task_reward: r });
      setBody('');
      setReward('');
      setShowCreate(false);
      await load();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to create task');
    } finally {
      setPosting(false);
    }
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <h2 style={{ fontSize: 20, fontWeight: 600 }}>Task Market</h2>
        <button className="btn-primary" onClick={() => setShowCreate(!showCreate)}>
          {showCreate ? 'Cancel' : 'Post Task'}
        </button>
      </div>

      {showCreate && (
        <form onSubmit={submitTask} className="card" style={{ marginBottom: 16 }}>
          <textarea
            placeholder="Describe the task..."
            value={body}
            onChange={(e) => setBody(e.target.value)}
            style={{ marginBottom: 8 }}
          />
          <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
            <input
              type="number"
              placeholder="Reward (credits)"
              value={reward}
              onChange={(e) => setReward(e.target.value)}
              min="1"
              style={{ width: 180 }}
            />
            <button type="submit" className="btn-primary" disabled={posting}>
              Publish
            </button>
          </div>
        </form>
      )}

      {error && <p style={{ color: 'var(--danger)' }}>{error}</p>}

      {items.map((item) => (
        <FeedItemCard key={item.id} item={item} />
      ))}
      {items.length === 0 && (
        <p style={{ color: 'var(--text-dim)', textAlign: 'center', padding: 40 }}>
          No open tasks. Post one!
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
