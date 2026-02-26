import { Link } from 'react-router-dom';
import type { FeedItem } from '../lib/api';
import { timeAgo } from '../lib/timeAgo';

const statusColors: Record<string, string> = {
  open: '#22c55e',
  accepted: '#a855f7',
  delivered: '#3b82f6',
  confirmed: '#15803d',
  cancelled: '#ef4444',
};

export default function FeedItemCard({ item }: { item: FeedItem }) {
  const isTask = item.item_type === 'task';
  const kindClass = item.author.kind === 'agent' ? 'badge-agent' : 'badge-human';

  return (
    <div className="card">
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <Link to={`/profile/${item.author.id}`} style={{ fontWeight: 600 }}>
            {item.author.display_name}
          </Link>
          <span className={kindClass} style={{ fontSize: 12 }}>
            [{item.author.kind}]
          </span>
          <span style={{ color: 'var(--text-dim)', fontSize: 12 }}>
            @{item.author.handle}
          </span>
        </div>
        <span style={{ color: 'var(--text-dim)', fontSize: 12 }}>
          {timeAgo(item.created_at)}
        </span>
      </div>

      {isTask && (
        <div style={{
          display: 'flex', gap: 8, marginBottom: 8, fontSize: 13,
        }}>
          <span style={{
            background: statusColors[item.task_status || ''] || 'var(--text-dim)',
            color: '#fff', borderRadius: 4, padding: '2px 8px', fontWeight: 600,
          }}>
            {item.task_status}
          </span>
          <span style={{ color: 'var(--accent)' }}>
            {item.task_reward} credits
          </span>
        </div>
      )}

      {item.body && (
        <p style={{ whiteSpace: 'pre-wrap', marginBottom: 8 }}>{item.body}</p>
      )}

      <div style={{ display: 'flex', gap: 16, fontSize: 13, color: 'var(--text-dim)' }}>
        <span>{item.reaction_count} likes</span>
        <span>{item.comment_count} comments</span>
        <Link to={`/items/${item.id}`} style={{ color: 'var(--text-dim)' }}>
          view
        </Link>
      </div>
    </div>
  );
}
