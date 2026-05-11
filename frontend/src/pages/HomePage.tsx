import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { getPlans, recommend, RouteRecommendation, PlanResponse } from '../api/client';
import RouteCard from '../components/RouteCard';

const HomePage: React.FC = () => {
  const navigate = useNavigate();
  const email = localStorage.getItem('email') || '';
  const displayName = email.split('@')[0] || 'Мандрівник';

  const [plans, setPlans] = useState<PlanResponse[]>([]);
  const [date, setDate] = useState('');
  const [recs, setRecs] = useState<RouteRecommendation[]>([]);
  const [loading, setLoading] = useState(false);
  const [recCount, setRecCount] = useState<number | null>(null);
  const [noProfile, setNoProfile] = useState(false);

  const fetchPlans = useCallback(async () => {
    try {
      const data = await getPlans();
      setPlans(data);
    } catch {}
  }, []);

  useEffect(() => {
    fetchPlans();
    try {
      const saved = localStorage.getItem('tropa_recommendations');
      if (saved) {
        const { date: savedDate, recs: savedRecs } = JSON.parse(saved);
        setDate(savedDate);
        setRecs(savedRecs);
        setRecCount(savedRecs.length);
      }
    } catch {}
  }, [fetchPlans]);

  const handleRecommend = async () => {
    if (!date) return;
    setLoading(true);
    setNoProfile(false);
    try {
      const data = await recommend({ planned_date: date });
      setRecs(data);
      setRecCount(data.length);
      localStorage.setItem('tropa_recommendations', JSON.stringify({ date, recs: data }));
    } catch (err: any) {
      if (err?.response?.status === 400) setNoProfile(true);
    }
    setLoading(false);
  };

  const planned = plans.filter((p) => p.status === 'planned').length;
  const completed = plans.filter((p) => p.status === 'completed').length;

  const statCard: React.CSSProperties = {
    background: '#fff',
    borderRadius: 12,
    padding: '20px 24px',
    boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
    textAlign: 'center',
  };

  return (
    <div style={{ maxWidth: 1100, margin: '0 auto', padding: '28px 20px' }}>

      {/* Welcome banner */}
      <div style={{
        background: 'linear-gradient(135deg, #3B5240 0%, #5A6E5E 100%)',
        borderRadius: 16,
        padding: '32px 36px',
        marginBottom: 24,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: 16,
      }}>
        <div>
          <h1 style={{ color: '#fff', fontSize: 26, fontWeight: 700, margin: '0 0 6px' }}>
            Вітаємо, {displayName}! 👋
          </h1>
          <p style={{ color: 'rgba(255,255,255,0.8)', fontSize: 14, margin: 0 }}>
            Заповніть профіль для персональних рекомендацій
          </p>
        </div>
        <button
          onClick={() => navigate('/profile')}
          style={{
            padding: '10px 22px',
            borderRadius: 8,
            border: '2px solid #fff',
            background: 'transparent',
            color: '#fff',
            fontSize: 14,
            fontWeight: 600,
            cursor: 'pointer',
            whiteSpace: 'nowrap',
          }}
        >
          Налаштувати профіль →
        </button>
      </div>

      {/* Stat cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16, marginBottom: 32 }}>
        <div style={statCard}>
          <div style={{ fontSize: 32, fontWeight: 700, color: '#3B5240' }}>{planned}</div>
          <div style={{ fontSize: 13, color: '#757575', marginTop: 4 }}>Заплановані походи</div>
        </div>
        <div style={statCard}>
          <div style={{ fontSize: 32, fontWeight: 700, color: '#FF9800' }}>
            {recCount !== null ? recCount : '—'}
          </div>
          <div style={{ fontSize: 13, color: '#757575', marginTop: 4 }}>Рекомендацій</div>
        </div>
        <div style={statCard}>
          <div style={{ fontSize: 32, fontWeight: 700, color: '#4CAF50' }}>{completed}</div>
          <div style={{ fontSize: 13, color: '#757575', marginTop: 4 }}>Завершених походів</div>
        </div>
      </div>

      {/* Section header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
        <h2 style={{ fontSize: 20, fontWeight: 700, color: '#212121' }}>Рекомендовані маршрути</h2>
        <button
          onClick={() => navigate('/routes')}
          style={{
            background: 'none',
            border: 'none',
            color: '#3B5240',
            fontSize: 14,
            fontWeight: 600,
            cursor: 'pointer',
            padding: 0,
          }}
        >
          Всі маршрути →
        </button>
      </div>

      {/* Date picker + button */}
      <div style={{
        background: '#fff',
        borderRadius: 12,
        padding: '20px 24px',
        boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
        marginBottom: 24,
        display: 'flex',
        alignItems: 'flex-end',
        gap: 16,
        flexWrap: 'wrap',
      }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6, flex: 1, minWidth: 200 }}>
          <label style={{ fontSize: 12, fontWeight: 600, color: '#757575', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
            Дата походу
          </label>
          <input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            style={{
              padding: '10px 14px',
              borderRadius: 8,
              border: '1.5px solid #E0E0E0',
              fontSize: 14,
              outline: 'none',
              color: '#212121',
            }}
          />
        </div>
        <button
          onClick={handleRecommend}
          disabled={!date || loading}
          style={{
            padding: '10px 28px',
            borderRadius: 8,
            border: 'none',
            background: !date || loading ? '#B5C4AA' : '#3B5240',
            color: '#fff',
            fontSize: 14,
            fontWeight: 600,
            cursor: !date || loading ? 'default' : 'pointer',
            whiteSpace: 'nowrap',
          }}
        >
          {loading ? 'Завантаження...' : 'Отримати рекомендації'}
        </button>
      </div>

      {/* Route cards */}
      {recs.length > 0 && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: 16 }}>
          {recs.map((rec) => (
            <RouteCard
              key={rec.id}
              route={rec}
              savedDate={date}
              onPlanSaved={fetchPlans}
              onDetailClick={() => navigate(`/routes/${rec.id}`)}
            />
          ))}
        </div>
      )}

      {noProfile && (
        <div style={{
          background: '#fff', borderRadius: 12, padding: '32px 24px',
          boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
          textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 16,
        }}>
          <span style={{ fontSize: 44 }}>👤</span>
          <div>
            <p style={{ margin: '0 0 6px', fontSize: 16, fontWeight: 700, color: '#212121' }}>
              Профіль не заповнено
            </p>
            <p style={{ margin: 0, fontSize: 14, color: '#757575' }}>
              Щоб отримати персональні рекомендації, вкажіть свої характеристики
            </p>
          </div>
          <button
            onClick={() => navigate('/profile')}
            style={{
              padding: '10px 28px', borderRadius: 8, border: 'none',
              background: '#3B5240', color: '#fff',
              fontSize: 14, fontWeight: 600, cursor: 'pointer',
            }}
          >
            Заповнити профіль →
          </button>
        </div>
      )}

      {!noProfile && recs.length === 0 && recCount !== null && (
        <div style={{ textAlign: 'center', padding: 48, color: '#757575' }}>
          <div style={{ fontSize: 40, marginBottom: 12 }}>🔍</div>
          <p>Маршрутів не знайдено</p>
        </div>
      )}
    </div>
  );
};

export default HomePage;
