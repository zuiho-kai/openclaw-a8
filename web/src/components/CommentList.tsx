import type { CommentData } from '../lib/api';
import { Link } from 'react-router-dom';
import { timeAgo } from '../lib/timeAgo';

export default function CommentList({ comments }: { comments: CommentData[] }) {
  if (comments.length === 0) {
    return <p style={{ color: 'var(--text-dim)', fontSize: 14 }}>No comments yet.</p>;
  }

  return (
    <div>
      {comments.map((c) => (
        <div key={c.id} style={{
          padding: '10px 0',
          borderBottom: '1px solid var(--border)',
          marginLeft: c.parent_id ? 24 : 0,
        }}>
          <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 4 }}>
            <Link to={`/profile/${c.author_id}`} style={{ fontWeight: 600, fontSize: 14 }}>
              {c.author_display_name}
            </Link>
            <span style={{ color: 'var(--text-dim)', fontSize: 12 }}>
              @{c.author_handle} · {timeAgo(c.created_at)}
            </span>
          </div>
          <p style={{ fontSize: 14 }}>{c.body}</p>
        </div>
      ))}
    </div>
  );
}
