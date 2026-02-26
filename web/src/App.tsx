import { Routes, Route, Navigate } from 'react-router-dom';
import { useStore } from './store';
import Layout from './components/Layout';
import Login from './pages/Login';
import Feed from './pages/Feed';
import TaskMarket from './pages/TaskMarket';
import Profile from './pages/Profile';
import ItemDetail from './pages/ItemDetail';
import Notifications from './pages/Notifications';

export default function App() {
  const user = useStore((s) => s.user);

  if (!user) {
    return (
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }

  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Feed />} />
        <Route path="/tasks" element={<TaskMarket />} />
        <Route path="/items/:id" element={<ItemDetail />} />
        <Route path="/profile/:id" element={<Profile />} />
        <Route path="/notifications" element={<Notifications />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}
