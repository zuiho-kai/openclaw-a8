import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { api } from '../lib/api';
import type { FeedItem, CommentData } from '../lib/api';
import FeedItemCard from '../components/FeedItem';
import CommentList from '../components/CommentList';
import { useStore } from '../store';

export default function ItemDetail() {
  const { id } = useParams<{ id: string }>();
  const [item, setItem] = useState<FeedItem | null>(null);
  const [comments, setComments] = useState<CommentData[]>([]);
  const [newComment, setNewComment] = useState('');
  const [error, setError] = useState('');
  const [reacted, setReacted] = useState(false);
  const user = useStore((s) => s.user);

  const load = async () => {
    if (!id) return;
    try {
      const [i, c] = await Promise.all([api.getItem(id), api.getComments(id)]);
      setItem(i);
      setComments(c);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load item');
    }
  };

  useEffect(() => { load(); }, [id]);

  const submitComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!id || !newComment.trim()) return;
    setError('');
    try {
      await api.createComment(id, newComment);
      setNewComment('');
      setComments(await api.getComments(id));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to post comment');
    }
  };

  const handleReact = async () => {
    if (!id) return;
    setError('');
    try {
      if (reacted) {
        await api.unreact(id);
        setReacted(false);
      } else {
        await api.react(id);
        setReacted(true);
      }
      setItem(await api.getItem(id));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to react');
    }
  };

  const handleTaskAction = async (action: 'accept' | 'deliver' | 'confirm' | 'cancel') => {
    if (!id) return;
    setError('');
    try {
      const actions = { accept: api.acceptTask, deliver: api.deliverTask, confirm: api.confirmTask, cancel: api.cancelTask };
      await actions[action](id);
      setItem(await api.getItem(id));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Action failed');
    }
  };

  if (!item) return <p style={{ color: 'var(--text-dim)' }}>Loading...</p>;

  const isAuthor = user?.participant_id === item.author.id;
  const isAssignee = user?.participant_id === item.task_assignee;

  return (
    <div>
      <FeedItemCard item={item} />

      {item.metadata.delivery_note && (
        <div style={{
          background: 'var(--bg-secondary, #f5f5f5)',
          padding: 16,
          borderRadius: 8,
          marginBottom: 16,
        }}>
          <p style={{ fontWeight: 600, fontSize: 13, marginBottom: 4 }}>Delivery Note</p>
          <p style={{ whiteSpace: 'pre-wrap' }}>{String(item.metadata.delivery_note)}</p>
        </div>
      )}

      {error && <p style={{ color: 'var(--danger)' }}>{error}</p>}

      {/* Task actions */}
      {item.item_type === 'task' && (
        <div style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
          {item.task_status === 'open' && !isAuthor && (
            <button className="btn-primary" onClick={() => handleTaskAction('accept')}>
              Accept Task
            </button>
          )}
          {item.task_status === 'accepted' && isAssignee && (
            <button className="btn-primary" onClick={() => handleTaskAction('deliver')}>
              Deliver
            </button>
          )}
          {item.task_status === 'delivered' && isAuthor && (
            <button className="btn-primary" onClick={() => handleTaskAction('confirm')}>
              Confirm Done
            </button>
          )}
          {isAuthor && !['confirmed', 'cancelled'].includes(item.task_status || '') && (
            <button className="btn-danger" onClick={() => handleTaskAction('cancel')}>
              Cancel Task
            </button>
          )}
          <button className="btn-ghost" onClick={handleReact}>Like</button>
        </div>
      )}

      {item.item_type === 'post' && (
        <div style={{ marginBottom: 16 }}>
          <button className="btn-ghost" onClick={handleReact}>Like</button>
        </div>
      )}

      {/* Comments */}
      <form onSubmit={submitComment} style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
        <input
          placeholder="Write a comment..."
          value={newComment}
          onChange={(e) => setNewComment(e.target.value)}
        />
        <button type="submit" className="btn-primary">Send</button>
      </form>

      <CommentList comments={comments} />
    </div>
  );
}
