import { useEffect, useState } from 'react';
import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { ProtectedRoute, useAuth } from '../entities/user/AuthContext';
import Layout from '../shared/ui/Layout';
import HistoryPage from '../pages/HistoryPage';
import HomePage from '../pages/HomePage';
import CarPage from '../pages/CarPage';
import PhotoPage from '../pages/PhotoPage';
import AuthPage from '../pages/AuthPage';
import { isCarValid, type Car } from '../entities/car/model';

export default function App() {
  const { user } = useAuth();
  const [car, setCar] = useState<Car>({ brand: '', model: '', year: '', body: '' });
  const [photo, setPhoto] = useState<File | null>(null);
  const { pathname } = useLocation();

  useEffect(() => {
    setCar({ brand: '', model: '', year: '', body: '' });
    setPhoto(null);
  }, [user?.id]);

  useEffect(() => {
    const titles: Record<string, string> = { '/history': 'История осмотров', '/': 'Начало', '/car': 'Автомобиль', '/photo': 'Фотография', '/login': 'Вход', '/register': 'Регистрация' };
    document.title = `${titles[pathname] || 'Начало'} — Осмотр авто`;
    document.querySelector<HTMLElement>('h1')?.focus();
  }, [pathname]);

  return (
    <Layout>
      <Routes>
        <Route path="/login" element={<>{user ? <Navigate to="/history" replace /> : <AuthPage key="login" />}</>} />
        <Route path="/register" element={<>{user ? <Navigate to="/history" replace /> : <AuthPage key="register" registration />}</>} />
        <Route path="/" element={<HomePage />} />
        <Route element={<ProtectedRoute />}>
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/car" element={<CarPage car={car} onChange={setCar} />} />
        <Route path="/photo" element={isCarValid(car) ? <PhotoPage car={car} photo={photo} onChange={setPhoto} /> : <Navigate to="/car" replace />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}


