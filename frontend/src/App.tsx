import React, { useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate, NavLink } from 'react-router-dom';
import LoginPage from './pages/LoginPage';
import HomePage from './pages/HomePage';
import ProfilePage from './pages/ProfilePage';
import PlansPage from './pages/PlansPage';
import RoutesPage from './pages/RoutesPage';
import RouteDetailPage from './pages/RouteDetailPage';
import './index.css';

const MountainLogo: React.FC<{ size?: number }> = ({ size = 26 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <polygon points="4,28 15,7 26,28" fill="#8EAA5C" />
    <polygon points="13,28 21,13 29,28" fill="#5A6E5E" />
    <polygon points="11.5,12.5 15,7 18.5,12.5 15,10.5" fill="#D4D9B0" />
  </svg>
);

const Navbar: React.FC<{ onLogout: () => void }> = ({ onLogout }) => {
  const base: React.CSSProperties = {
    display: 'flex',
    alignItems: 'center',
    gap: 6,
    padding: '6px 16px',
    borderRadius: 20,
    fontSize: 14,
    fontWeight: 600,
    color: 'rgba(255,255,255,0.80)',
    textDecoration: 'none',
    transition: 'background 0.15s, color 0.15s',
    whiteSpace: 'nowrap',
  };

  const linkStyle = ({ isActive }: { isActive: boolean }): React.CSSProperties => ({
    ...base,
    ...(isActive ? { background: '#D4D9B0', color: '#3B5240' } : {}),
  });

  return (
    <nav style={{
      display: 'flex',
      alignItems: 'center',
      padding: '0 24px',
      height: 56,
      background: '#3B5240',
      boxShadow: '0 2px 8px rgba(0,0,0,0.18)',
      position: 'sticky',
      top: 0,
      zIndex: 1000,
      gap: 16,
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, minWidth: 110 }}>
        <MountainLogo size={26} />
        <span style={{ fontSize: 20, fontWeight: 800, color: '#fff', letterSpacing: '-0.3px' }}>Tropa</span>
      </div>

      <div style={{ display: 'flex', gap: 4, flex: 1, justifyContent: 'center' }}>
        <NavLink to="/" end style={linkStyle}>🏠 Головна</NavLink>
        <NavLink to="/routes" style={linkStyle}>🗺️ Маршрути</NavLink>
        <NavLink to="/plans" style={linkStyle}>📅 Походи</NavLink>
        <NavLink to="/profile" style={linkStyle}>👤 Профіль</NavLink>
      </div>

      <div style={{ minWidth: 110, display: 'flex', justifyContent: 'flex-end' }}>
        <button
          onClick={onLogout}
          style={{
            background: 'none',
            border: 'none',
            cursor: 'pointer',
            fontSize: 14,
            fontWeight: 600,
            color: 'rgba(255,255,255,0.65)',
            padding: '6px 4px',
          }}
        >
          Вихід
        </button>
      </div>
    </nav>
  );
};

const App: React.FC = () => {
  const [token, setToken] = useState(localStorage.getItem('token'));

  const handleLogin = () => setToken(localStorage.getItem('token'));

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('email');
    localStorage.removeItem('tropa_recommendations');
    setToken(null);
  };

  const authenticated = !!token;

  return (
    <BrowserRouter>
      {authenticated && <Navbar onLogout={handleLogout} />}
      <div style={{ minHeight: authenticated ? 'calc(100vh - 56px)' : '100vh', background: '#F0F2EA' }}>
        <Routes>
          <Route
            path="/login"
            element={authenticated ? <Navigate to="/" replace /> : <LoginPage onLogin={handleLogin} />}
          />
          <Route path="/" element={authenticated ? <HomePage /> : <Navigate to="/login" replace />} />
          <Route path="/routes" element={authenticated ? <RoutesPage /> : <Navigate to="/login" replace />} />
          <Route path="/profile" element={authenticated ? <ProfilePage /> : <Navigate to="/login" replace />} />
          <Route path="/plans" element={authenticated ? <PlansPage /> : <Navigate to="/login" replace />} />
          <Route path="/routes/:id" element={authenticated ? <RouteDetailPage /> : <Navigate to="/login" replace />} />
          <Route path="*" element={<Navigate to={authenticated ? '/' : '/login'} replace />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
};

export default App;
