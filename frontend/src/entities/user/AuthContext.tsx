import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { Alert, Button } from '@mui/material';
import { Navigate, Outlet } from 'react-router-dom';
import { api, ApiError, refreshSession, signIn, signOut, type User } from '../../shared/api/client';

type Auth = {
  user: User | null;
  login: (registration: boolean, data: { name?: string; email: string; password: string }) => Promise<void>;
  logout: () => Promise<void>;
};

const AuthContext = createContext<Auth | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function restore() {
    setLoading(true);
    setError('');
    try {
      await refreshSession();
      setUser(await api<User>('/auth/me'));
    } catch (reason) {
      if (!(reason instanceof ApiError) || reason.status !== 401) setError(reason instanceof Error ? reason.message : 'Ошибка входа');
    } finally { setLoading(false); }
  }

  useEffect(() => {
    const ended = () => setUser(null);
    window.addEventListener('session-ended', ended);
    void restore();
    return () => window.removeEventListener('session-ended', ended);
  }, []);

  if (loading) return <p role="status">Проверка сессии…</p>;
  if (error) return <Alert severity="error">{error}<Button onClick={restore}>Повторить</Button></Alert>;

  return <AuthContext.Provider value={{ user,
    login: async (registration, data) => setUser(await signIn(registration, data)),
    logout: async () => { await signOut(); setUser(null); },
  }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('Отсутствует AuthProvider');
  return context;
}

export function ProtectedRoute() {
  const { user } = useAuth();
  return user ? <Outlet /> : <Navigate to="/login" replace />;
}
