import { create } from 'zustand';

interface User {
  token: string;
  participant_id: string;
  handle: string;
  display_name: string;
  kind: string;
}

interface AppState {
  user: User | null;
  setUser: (user: User | null) => void;
  logout: () => void;
}

function isTokenExpired(token: string): boolean {
  try {
    const payload = JSON.parse(atob(token.split('.')[1]));
    if (payload.exp && payload.exp < Date.now() / 1000) return true;
    return false;
  } catch {
    return true;
  }
}

export const useStore = create<AppState>((set) => {
  // Restore from localStorage
  let initial: User | null = null;
  try {
    const stored = localStorage.getItem('user');
    if (stored) {
      const parsed = JSON.parse(stored) as User;
      if (parsed.token && !isTokenExpired(parsed.token)) {
        initial = parsed;
      } else {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
      }
    }
  } catch {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
  }

  return {
    user: initial,
    setUser: (user) => {
      if (user) {
        localStorage.setItem('token', user.token);
        localStorage.setItem('user', JSON.stringify(user));
      }
      set({ user });
    },
    logout: () => {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      set({ user: null });
    },
  };
});
