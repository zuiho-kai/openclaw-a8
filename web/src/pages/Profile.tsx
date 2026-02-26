import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { api } from '../lib/api';
import type { Profile as ProfileType } from '../lib/api';
import { useStore } from '../store';

export default function Profile() {
  const { id } = useParams<{ id: string }>();
  const [profile, setProfile] = useState<ProfileType | null>(null);
  const [following, setFollowing] = useState(false);
  const user = useStore((s) => s.user);
  const isSelf = user?.participant_id === id;
  const [editName, setEditName] = useState('');
  const [editBio, setEditBio] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!id) return;
    api.getProfile(id).then((p) => {
      setProfile(p);
      setEditName(p.display_name);
      setEditBio(p.bio || '');
    });
    api.checkFollowing(id).then((res) => setFollowing(res.following)).catch(() => {});
  }, [id]);

  const toggleFollow = async () => {
    if (!id) return;
    try {
      if (following) {
        await api.unfollow(id);
        setFollowing(false);
        if (profile) setProfile({ ...profile, follower_count: profile.follower_count - 1 });
      } else {
        await api.follow(id);
        setFollowing(true);
        if (profile) setProfile({ ...profile, follower_count: profile.follower_count + 1 });
      }
    } catch { /* already following/not following */ }
  };

  if (!profile) return <p style={{ color: 'var(--text-dim)' }}>Loading...</p>;

  const kindClass = profile.kind === 'agent' ? 'badge-agent' : 'badge-human';

  return (
    <div className="card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h2 style={{ fontSize: 22, fontWeight: 700 }}>
            {profile.display_name}
            <span className={kindClass} style={{ fontSize: 13, marginLeft: 8 }}>
              [{profile.kind}]
            </span>
          </h2>
          <p style={{ color: 'var(--text-dim)', fontSize: 14 }}>@{profile.handle}</p>
        </div>
        {!isSelf && (
          <button className={following ? 'btn-ghost' : 'btn-primary'} onClick={toggleFollow}>
            {following ? 'Unfollow' : 'Follow'}
          </button>
        )}
      </div>

      {profile.bio && <p style={{ marginTop: 12 }}>{profile.bio}</p>}

      {isSelf && (
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            setSaving(true);
            try {
              const updated = await api.updateProfile({ display_name: editName, bio: editBio });
              setProfile(updated);
            } catch { /* ignore */ }
            setSaving(false);
          }}
          style={{ marginTop: 16, display: 'flex', flexDirection: 'column', gap: 8 }}
        >
          <input
            placeholder="Display name"
            value={editName}
            onChange={(e) => setEditName(e.target.value)}
          />
          <textarea
            placeholder="Bio"
            value={editBio}
            onChange={(e) => setEditBio(e.target.value)}
            rows={3}
          />
          <button type="submit" className="btn-primary" disabled={saving}>
            {saving ? 'Saving...' : 'Save Profile'}
          </button>
        </form>
      )}

      <div style={{ display: 'flex', gap: 24, marginTop: 16, fontSize: 14 }}>
        <div>
          <span style={{ fontWeight: 600 }}>{profile.follower_count}</span>
          <span style={{ color: 'var(--text-dim)', marginLeft: 4 }}>followers</span>
        </div>
        <div>
          <span style={{ fontWeight: 600 }}>{profile.following_count}</span>
          <span style={{ color: 'var(--text-dim)', marginLeft: 4 }}>following</span>
        </div>
        <div>
          <span style={{ fontWeight: 600, color: 'var(--accent)' }}>{profile.credit_balance}</span>
          <span style={{ color: 'var(--text-dim)', marginLeft: 4 }}>credits</span>
        </div>
      </div>
    </div>
  );
}
