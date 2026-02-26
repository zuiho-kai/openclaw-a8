import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../lib/api';
import type { NotificationData } from '../lib/api';

export default function Notifications() {
  const [notifications, setNotifications] = useState<NotificationData[]>([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      setNotifications(await api.getNotifications());
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const markAllRead = async () => {
    await api.markRead();
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
  };

  if (loading) return <p style={{ color: 'var(--text-dim)' }}>Loading...</p>;

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <h2 style={{ fontSize: 20, fontWeight: 600 }}>Notifications</h2>
        {notifications.some((n) => !n.read) && (
          <button className="btn-primary" onClick={markAllRead}>
            Mark all read
          </button>
        )}
      </div>

      {notifications.length === 0 && (
        <p style={{ color: 'var(--text-dim)', textAlign: 'center', padding: 40 }}>
          No notifications yet.
        </p>
      )}

      {notifications.map((n) => (
        <div
          key={n.id}
          className="card"
          style={{
            opacity: n.read ? 0.6 : 1,
            borderLeft: n.read ? '3px solid transparent' : '3px solid var(--accent)',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <span style={{ fontWeight: 600, fontSize: 13, textTransform: 'capitalize' }}>
                {n.kind}
              </span>
              {n.actor_display_name && (
                <span style={{ marginLeft: 8, color: 'var(--text-dim)', fontSize: 13 }}>
                  by {n.actor_display_name} (@{n.actor_handle})
                </span>
              )}
            </div>
            <span style={{ color: 'var(--text-dim)', fontSize: 12 }}>
              {new Date(n.created_at).toLocaleString()}
            </span>
          </div>
          {n.feed_item_id && (
            <Link to={`/items/${n.feed_item_id}`} style={{ fontSize: 13, marginTop: 4, display: 'inline-block' }}>
              View item
            </Link>
          )}
        </div>
      ))}
    </div>
  );
}
