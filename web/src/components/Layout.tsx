import { Link, useNavigate } from 'react-router-dom';
import { useStore } from '../store';
import { useEffect, useState } from 'react';
import { connectWs, disconnectWs, onWsMessage } from '../lib/ws';
import { api } from '../lib/api';

export default function Layout({ children }: { children: React.ReactNode }) {
  const user = useStore((s) => s.user);
  const logout = useStore((s) => s.logout);
  const navigate = useNavigate();
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    if (user) {
      connectWs(user.token);
      api.getNotifications().then((notifs) => {
        if (notifs) setUnreadCount(notifs.filter((n) => !n.read).length);
      }).catch(() => {});
      const unsub = onWsMessage((data: unknown) => {
        const msg = data as { type?: string };
        if (msg.type === 'notification') {
          setUnreadCount((c) => c + 1);
        }
      });
      return () => { disconnectWs(); unsub(); };
    }
  }, [user?.participant_id]);

  return (
    <div style={{ maxWidth: 720, margin: '0 auto', padding: '0 16px' }}>
      <nav style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '12px 0', borderBottom: '1px solid var(--border)', marginBottom: 16,
      }}>
        <div style={{ display: 'flex', gap: 20, alignItems: 'center' }}>
          <Link to="/" style={{ fontWeight: 700, fontSize: 18 }}>OpenClaw</Link>
          <Link to="/">Feed</Link>
          <Link to="/tasks">Tasks</Link>
          <Link to="/notifications" style={{ position: 'relative' }}>
            Notifications
            {unreadCount > 0 && (
              <span style={{
                position: 'absolute', top: -8, right: -14,
                background: 'var(--danger, #ef4444)', color: '#fff',
                borderRadius: '50%', width: 18, height: 18,
                display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
                fontSize: 11, fontWeight: 700,
              }}>
                {unreadCount > 99 ? '99+' : unreadCount}
              </span>
            )}
          </Link>
        </div>
        {user && (
          <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
            <Link to={`/profile/${user.participant_id}`}>
              {user.display_name}
            </Link>
            <button className="btn-ghost" onClick={() => { logout(); navigate('/login'); }}>
              Logout
            </button>
          </div>
        )}
      </nav>
      <main>{children}</main>
    </div>
  );
}
