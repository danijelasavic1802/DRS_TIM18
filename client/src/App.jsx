import { Route, Routes } from 'react-router-dom';
import Navbar from './components/Navbar';
import { GuestRoute, ProtectedRoute } from './components/ProtectedRoute';
import RealtimeListeners from './components/RealtimeListeners';
import AdminPage from './pages/AdminPage';
import AuthorPage from './pages/AuthorPage';
import HomePage from './pages/HomePage';
import LoginPage from './pages/LoginPage';
import MyLogsPage from './pages/MyLogsPage';
import NotFoundPage from './pages/NotFoundPage';
import ProfilePage from './pages/ProfilePage';
import RegisterPage from './pages/RegisterPage';
import TrailCollectionPage from './pages/TrailCollectionPage';
import TrailDetailPage from './pages/TrailDetailPage';
import TrailFormPage from './pages/TrailFormPage';
import TrailsPage from './pages/TrailsPage';

export default function App() {
  return (
    <>
      <Navbar />
      <RealtimeListeners />
      <main>
        <Routes>
          <Route element={<GuestRoute />}>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
          </Route>
          <Route element={<ProtectedRoute />}>
            <Route path="/" element={<HomePage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/trails" element={<TrailsPage />} />
            <Route path="/trails/:id" element={<TrailDetailPage />} />
            <Route path="/favorites" element={<TrailCollectionPage kind="favorites" />} />
            <Route path="/my-logs" element={<MyLogsPage />} />
            <Route path="/authors/:id" element={<AuthorPage />} />
          </Route>
          <Route element={<ProtectedRoute roles={['AUTOR']} />}>
            <Route path="/trails/new" element={<TrailFormPage />} />
            <Route path="/trails/:id/edit" element={<TrailFormPage />} />
            <Route path="/my-trails" element={<TrailCollectionPage kind="mine" />} />
          </Route>
          <Route element={<ProtectedRoute roles={['ADMIN']} />}>
            <Route path="/admin" element={<AdminPage />} />
          </Route>
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </main>
    </>
  );
}
