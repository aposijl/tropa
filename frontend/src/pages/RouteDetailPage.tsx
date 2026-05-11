import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { MapContainer, TileLayer, Polyline, useMap } from 'react-leaflet';
import * as L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import {
  getRoute, getComments, addComment,
  RouteResponse, CommentResponse,
} from '../api/client';
import ElevationChart from '../components/ElevationChart';

const CARPATHIANS: [number, number] = [48.15, 24.50];

const downloadGpx = (name: string, coordinates: [number, number][]) => {
  const points = coordinates
    .map(([lat, lon]) => `      <trkpt lat="${lat}" lon="${lon}"></trkpt>`)
    .join('\n');
  const gpx = `<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="Tropa" xmlns="http://www.topografix.com/GPX/1/1">
  <trk>
    <name>${name}</name>
    <trkseg>
${points}
    </trkseg>
  </trk>
</gpx>`;
  const blob = new Blob([gpx], { type: 'application/gpx+xml' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${name.replace(/\s+/g, '_')}.gpx`;
  a.click();
  URL.revokeObjectURL(url);
};

const FitRoute: React.FC<{ coordinates: [number, number][] | null }> = ({ coordinates }) => {
  const map = useMap();
  useEffect(() => {
    if (coordinates && coordinates.length > 0) {
      map.fitBounds(L.latLngBounds(coordinates), { padding: [50, 50], maxZoom: 14 });
    }
  }, [coordinates, map]);
  return null;
};

const Chip: React.FC<{ label: string; color?: string; bg?: string }> = ({
  label, color = '#3B5240', bg = '#E8F0E0',
}) => (
  <span style={{
    padding: '4px 12px', borderRadius: 20, fontSize: 12,
    fontWeight: 500, background: bg, color,
    border: `1px solid ${color}33`,
    whiteSpace: 'nowrap',
  }}>
    {label}
  </span>
);

const card: React.CSSProperties = {
  background: '#fff',
  borderRadius: 12,
  padding: '24px',
  boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
  marginBottom: 20,
};

const RouteDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [route, setRoute] = useState<RouteResponse | null>(null);
  const [comments, setComments] = useState<CommentResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [commentText, setCommentText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');

  useEffect(() => {
    if (!id) return;
    Promise.all([getRoute(id), getComments(id)])
      .then(([r, c]) => { setRoute(r); setComments(c); })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [id]);

  const handleSubmit = async () => {
    if (!id || !commentText.trim()) return;
    setSubmitting(true);
    setSubmitError('');
    try {
      const c = await addComment(id, commentText.trim());
      setComments(prev => [...prev, c]);
      setCommentText('');
    } catch {
      setSubmitError('Не вдалося надіслати коментар.');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return (
    <div style={{ textAlign: 'center', padding: 80, color: '#757575' }}>Завантаження...</div>
  );

  if (!route) return (
    <div style={{ textAlign: 'center', padding: 80 }}>
      <p style={{ color: '#757575', marginBottom: 16 }}>Маршрут не знайдено.</p>
      <button
        onClick={() => navigate('/routes')}
        style={{
          padding: '9px 20px', borderRadius: 8, border: 'none',
          background: '#3B5240', color: '#fff', cursor: 'pointer',
          fontSize: 14, fontWeight: 600,
        }}
      >
        ← Назад до маршрутів
      </button>
    </div>
  );

  const stats: { label: string; value: string; icon: string }[] = [
    ...(route.distance_km != null     ? [{ label: 'Дистанція',     value: `${route.distance_km} км`,   icon: '📏' }] : []),
    ...(route.elevation_gain != null  ? [{ label: 'Набір висоти',  value: `${route.elevation_gain} м`, icon: '⬆️' }] : []),
    ...(route.max_elevation != null   ? [{ label: 'Макс. висота',  value: `${route.max_elevation} м`,  icon: '🏔️' }] : []),
    ...(route.difficulty != null      ? [{ label: 'Складність',    value: `${route.difficulty}/5`,      icon: '⭐' }] : []),
    ...(route.duration_days != null   ? [{ label: 'Тривалість',    value: `${route.duration_days} дн.`, icon: '🕐' }] : []),
  ];

  const hasEquip   = (route.required_equipment?.length ?? 0) > 0;
  const hasWinter  = (route.winter_equipment?.length ?? 0) > 0;
  const hasProfile = (route.elevation_profile?.length ?? 0) > 0;

  return (
    <div style={{ maxWidth: 900, margin: '0 auto', padding: '28px 20px' }}>

      {/* Back */}
      <button
        onClick={() => navigate('/routes')}
        style={{
          background: 'none', border: 'none', cursor: 'pointer',
          color: '#3B5240', fontSize: 14, fontWeight: 600,
          padding: '0 0 20px', display: 'flex', alignItems: 'center', gap: 6,
        }}
      >
        ← Маршрути
      </button>

      {/* Header */}
      <div style={card}>
        <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap' }}>
          <div>
            <h1 style={{ margin: '0 0 10px', fontSize: 26, fontWeight: 800, color: '#212121' }}>
              {route.name}
            </h1>
            {route.region_name && (
              <span style={{
                padding: '4px 14px', borderRadius: 20, fontSize: 13, fontWeight: 600,
                background: '#E8F0E0', color: '#3B5240',
              }}>
                {route.region_name}
              </span>
            )}
          </div>
          {route.coordinates && route.coordinates.length > 0 && (
            <button
              onClick={() => downloadGpx(route.name, route.coordinates!)}
              title="Завантажити GPX-трек"
              style={{
                padding: '8px 18px', borderRadius: 8, cursor: 'pointer',
                border: '1.5px solid #3B5240', background: 'transparent',
                color: '#3B5240', fontSize: 13, fontWeight: 600,
                display: 'flex', alignItems: 'center', gap: 6,
                whiteSpace: 'nowrap', flexShrink: 0,
              }}
            >
              ⬇ GPX
            </button>
          )}
        </div>

        {stats.length > 0 && (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 14, marginTop: 20 }}>
            {stats.map(s => (
              <div key={s.label} style={{
                background: '#F5F7F0', borderRadius: 10, padding: '12px 18px', minWidth: 110,
              }}>
                <div style={{ fontSize: 20, marginBottom: 4 }}>{s.icon}</div>
                <div style={{ fontSize: 18, fontWeight: 700, color: '#212121' }}>{s.value}</div>
                <div style={{ fontSize: 11, color: '#757575', textTransform: 'uppercase', letterSpacing: '0.5px', marginTop: 2 }}>
                  {s.label}
                </div>
              </div>
            ))}
          </div>
        )}

        {hasEquip && (
          <div style={{ marginTop: 20 }}>
            <div style={{ fontSize: 12, fontWeight: 600, color: '#757575', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: 8 }}>
              Обов'язкове спорядження
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
              {route.required_equipment!.map(e => <Chip key={e} label={e} />)}
            </div>
          </div>
        )}

        {hasWinter && (
          <div style={{ marginTop: 14 }}>
            <div style={{ fontSize: 12, fontWeight: 600, color: '#757575', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: 8 }}>
              Зимове спорядження
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
              {route.winter_equipment!.map(e => (
                <Chip key={e} label={e} color='#1565C0' bg='#E3F2FD' />
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Map */}
      <div style={{
        borderRadius: 12, overflow: 'hidden',
        boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
        marginBottom: 20, height: 420,
        position: 'relative', zIndex: 0,
      }}>
        <MapContainer center={CARPATHIANS} zoom={9} style={{ height: '100%', width: '100%' }}>
          <TileLayer
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          />
          {route.coordinates && route.coordinates.length > 0 && (
            <Polyline
              positions={route.coordinates}
              pathOptions={{ color: '#3B5240', weight: 5, opacity: 0.9 }}
            />
          )}
          <FitRoute coordinates={route.coordinates ?? null} />
        </MapContainer>
      </div>

      {/* Elevation chart */}
      {hasProfile && (
        <div style={card}>
          <div style={{ fontSize: 12, fontWeight: 600, color: '#3B5240', textTransform: 'uppercase', letterSpacing: '0.6px', marginBottom: 12 }}>
            Висотний профіль
          </div>
          <ElevationChart elevationProfile={route.elevation_profile!} />
        </div>
      )}

      {/* Comments */}
      <div style={card}>
        <h2 style={{ margin: '0 0 20px', fontSize: 18, fontWeight: 700, color: '#212121' }}>
          Коментарі{' '}
          {comments.length > 0 && (
            <span style={{ fontSize: 14, color: '#757575', fontWeight: 500 }}>({comments.length})</span>
          )}
        </h2>

        {comments.length === 0 && (
          <p style={{ color: '#9e9e9e', fontSize: 14, margin: '0 0 20px' }}>
            Поки немає коментарів. Будьте першим!
          </p>
        )}

        {comments.length > 0 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 18, marginBottom: 28 }}>
            {comments.map(c => (
              <div key={c.id} style={{ borderLeft: '3px solid #D4D9B0', paddingLeft: 16 }}>
                <div style={{ display: 'flex', gap: 10, alignItems: 'center', marginBottom: 6 }}>
                  <span style={{ fontSize: 13, fontWeight: 700, color: '#3B5240' }}>
                    {c.email.split('@')[0]}
                  </span>
                  <span style={{ fontSize: 12, color: '#9e9e9e' }}>
                    {new Date(c.created_at).toLocaleDateString('uk-UA', {
                      day: 'numeric', month: 'long', year: 'numeric',
                    })}
                  </span>
                </div>
                <p style={{ margin: 0, fontSize: 14, color: '#424242', lineHeight: 1.6 }}>{c.text}</p>
              </div>
            ))}
          </div>
        )}

        <div style={{ borderTop: comments.length > 0 ? '1px solid #F0F0F0' : 'none', paddingTop: comments.length > 0 ? 20 : 0 }}>
          <div style={{ fontSize: 13, fontWeight: 600, color: '#424242', marginBottom: 10 }}>
            Написати коментар
          </div>
          <textarea
            value={commentText}
            onChange={e => setCommentText(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter' && e.ctrlKey) handleSubmit(); }}
            placeholder="Поділіться враженнями про цей маршрут..."
            rows={3}
            style={{
              width: '100%', boxSizing: 'border-box',
              padding: '10px 14px', borderRadius: 8,
              border: '1.5px solid #E0E0E0', fontSize: 14,
              resize: 'vertical', outline: 'none',
              fontFamily: 'inherit', color: '#212121',
            }}
          />
          {submitError && (
            <p style={{ margin: '6px 0 0', color: '#D94F3D', fontSize: 13 }}>{submitError}</p>
          )}
          <button
            onClick={handleSubmit}
            disabled={submitting || !commentText.trim()}
            style={{
              marginTop: 10, padding: '9px 24px',
              borderRadius: 8, border: 'none',
              background: commentText.trim() ? '#3B5240' : '#E0E0E0',
              color: commentText.trim() ? '#fff' : '#9e9e9e',
              fontSize: 13, fontWeight: 600,
              cursor: submitting || !commentText.trim() ? 'default' : 'pointer',
              transition: 'background 0.15s',
            }}
          >
            {submitting ? 'Надсилання...' : 'Надіслати'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default RouteDetailPage;
