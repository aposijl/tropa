import React, { useState } from 'react';
import { login, register } from '../api/client';

type Tab = 'login' | 'register';

interface Props {
  onLogin: () => void;
}

const LoginPage: React.FC<Props> = ({ onLogin }) => {
  const [tab, setTab] = useState<Tab>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const resetForm = (next: Tab) => {
    setTab(next);
    setEmail('');
    setPassword('');
    setError('');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      if (tab === 'login') {
        const { access_token } = await login({ email, password });
        localStorage.removeItem('tropa_recommendations');
        localStorage.setItem('token', access_token);
        localStorage.setItem('email', email);
        onLogin();
      } else {
        await register({ email, password });
        const { access_token } = await login({ email, password });
        localStorage.removeItem('tropa_recommendations');
        localStorage.setItem('token', access_token);
        localStorage.setItem('email', email);
        onLogin();
      }
    } catch (err: any) {
      const detail = err?.response?.data?.detail;
      if (typeof detail === 'string') setError(detail);
      else if (Array.isArray(detail)) setError(detail[0]?.msg ?? 'Помилка валідації.');
      else setError('Щось пішло не так. Спробуйте ще раз.');
    } finally {
      setLoading(false);
    }
  };

  const inp: React.CSSProperties = {
    padding: '10px 14px',
    borderRadius: 8,
    border: '1.5px solid #E0E0E0',
    fontSize: 14,
    outline: 'none',
    width: '100%',
    marginBottom: 12,
    transition: 'border-color 0.15s',
  };

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      background: 'linear-gradient(150deg, #2A3C2F 0%, #3B5240 50%, #5A6E5E 100%)',
    }}>
      <div style={{
        background: '#fff',
        borderRadius: 16,
        padding: '40px 36px',
        width: '100%',
        maxWidth: 400,
        boxShadow: '0 20px 60px rgba(0,0,0,0.30)',
      }}>
        <div style={{ textAlign: 'center', marginBottom: 28 }}>
          <svg width="56" height="56" viewBox="0 0 48 48" style={{ marginBottom: 10 }}>
            <rect width="48" height="48" rx="12" fill="#3B5240"/>
            <polygon points="6,38 22,10 38,38" fill="#8EAA5C"/>
            <polygon points="19,38 30,18 41,38" fill="#5A6E5E"/>
            <polygon points="17.5,17 22,10 26.5,17 22,14.5" fill="#D4D9B0"/>
          </svg>
          <h1 style={{ fontSize: 26, fontWeight: 800, color: '#3B5240', margin: 0, letterSpacing: '-0.3px' }}>Tropa</h1>
          <p style={{ fontSize: 13, color: '#5A6E5E', marginTop: 4 }}>Планувальник гірських походів</p>
        </div>

        <div style={{
          display: 'flex',
          background: '#F0F2EA',
          borderRadius: 8,
          padding: 4,
          marginBottom: 24,
        }}>
          {(['login', 'register'] as Tab[]).map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => resetForm(t)}
              style={{
                flex: 1,
                padding: '8px 0',
                border: 'none',
                borderRadius: 6,
                cursor: 'pointer',
                fontWeight: 600,
                fontSize: 14,
                transition: 'all 0.15s',
                background: tab === t ? '#fff' : 'transparent',
                color: tab === t ? '#3B5240' : '#5A6E5E',
                boxShadow: tab === t ? '0 1px 4px rgba(0,0,0,0.12)' : 'none',
              }}
            >
              {t === 'login' ? 'Вхід' : 'Реєстрація'}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column' }}>
          <label style={{ fontSize: 13, fontWeight: 600, color: '#212121', marginBottom: 6 }}>Email</label>
          <input
            style={inp}
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            required
            autoComplete="email"
          />

          <label style={{ fontSize: 13, fontWeight: 600, color: '#212121', marginBottom: 6 }}>Пароль</label>
          <input
            style={inp}
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder={tab === 'register' ? 'Мінімум 6 символів' : '••••••••'}
            required
            minLength={tab === 'register' ? 6 : undefined}
            autoComplete={tab === 'login' ? 'current-password' : 'new-password'}
          />

          {error && (
            <div style={{
              marginBottom: 12,
              padding: '10px 14px',
              borderRadius: 8,
              background: '#FFEBEE',
              border: '1px solid #FFCDD2',
              color: '#C62828',
              fontSize: 13,
            }}>
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            style={{
              padding: '12px 0',
              borderRadius: 8,
              border: 'none',
              background: '#3B5240',
              color: '#fff',
              fontSize: 15,
              fontWeight: 600,
              cursor: loading ? 'wait' : 'pointer',
              marginTop: 4,
              transition: 'background 0.15s',
            }}
          >
            {loading ? 'Зачекайте...' : tab === 'login' ? 'Увійти' : 'Створити акаунт'}
          </button>
        </form>
      </div>
    </div>
  );
};

export default LoginPage;
