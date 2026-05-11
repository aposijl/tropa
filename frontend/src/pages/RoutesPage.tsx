import React, { useState, useEffect, useMemo, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { MapContainer, TileLayer, Polyline, Tooltip, useMap } from 'react-leaflet';
import * as L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { getRoutes, RouteResponse } from '../api/client';
import RouteCard from '../components/RouteCard';
import ElevationChart from '../components/ElevationChart';

const CARPATHIANS: [number, number] = [48.15, 24.50];

const FlyToRoute: React.FC<{ coordinates: [number, number][] | null }> = ({ coordinates }) => {
  const map = useMap();
  useEffect(() => {
    if (coordinates && coordinates.length > 0) {
      map.fitBounds(L.latLngBounds(coordinates), { padding: [40, 40], maxZoom: 13 });
    }
  }, [coordinates, map]);
  return null;
};

const RoutesPage: React.FC = () => {
  const navigate = useNavigate();
  const [routes, setRoutes] = useState<RouteResponse[]>([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState('');
  const [region, setRegion] = useState('');
  const [diffMin, setDiffMin] = useState(1);
  const [diffMax, setDiffMax] = useState(5);
  const [maxDist, setMaxDist] = useState(50);

  const [applied, setApplied] = useState({ search: '', region: '', diffMin: 1, diffMax: 5, maxDist: 50 });
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const mapRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    getRoutes()
      .then(setRoutes)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const regions = useMemo(() => {
    const names = routes.map((r) => r.region_name).filter(Boolean) as string[];
    return Array.from(new Set(names)).sort();
  }, [routes]);

  const filtered = useMemo(() => {
    const q = applied.search.toLowerCase();
    return routes.filter((r) => {
      if (q && !r.name.toLowerCase().includes(q)) return false;
      if (applied.region && r.region_name !== applied.region) return false;
      if (r.difficulty != null) {
        if (r.difficulty < applied.diffMin || r.difficulty > applied.diffMax) return false;
      }
      if (r.distance_km != null && r.distance_km > applied.maxDist) return false;
      return true;
    });
  }, [routes, applied]);

  const selectedRoute = useMemo(
    () => filtered.find((r) => r.id === selectedId) ?? null,
    [filtered, selectedId],
  );

  const handleSelectRoute = (id: string) => {
    const isDeselect = id === selectedId;
    setSelectedId(isDeselect ? null : id);
    if (!isDeselect) {
      mapRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  };

  const handleMapRouteClick = (id: string) => {
    setSelectedId((prev) => (prev === id ? null : id));
    // scroll to chart if the route has an elevation profile
    setTimeout(() => {
      chartRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }, 300);
  };

  const handleSearch = () => { setApplied({ search, region, diffMin, diffMax, maxDist }); setSelectedId(null); };
  const handleReset = () => {
    setSearch('');
    setRegion('');
    setDiffMin(1);
    setDiffMax(5);
    setMaxDist(50);
    setApplied({ search: '', region: '', diffMin: 1, diffMax: 5, maxDist: 50 });
    setSelectedId(null);
  };

  const inp: React.CSSProperties = {
    padding: '9px 12px',
    borderRadius: 8,
    border: '1.5px solid #E0E0E0',
    fontSize: 14,
    outline: 'none',
    color: '#212121',
    background: '#fff',
  };

  const hasElevation = !!(selectedRoute?.elevation_profile?.length);

  return (
    <div style={{ maxWidth: 1100, margin: '0 auto', padding: '28px 20px' }}>
      <h1 style={{ fontSize: 24, fontWeight: 700, color: '#212121', marginBottom: 20 }}>Маршрути</h1>

      {/* Filter panel */}
      <div style={{
        background: '#fff',
        borderRadius: 12,
        padding: '20px 24px',
        boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
        marginBottom: 24,
        display: 'flex',
        flexWrap: 'wrap',
        gap: 16,
        alignItems: 'flex-end',
      }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6, flex: 1, minWidth: 200 }}>
          <label style={{ fontSize: 12, fontWeight: 600, color: '#757575', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
            Назва
          </label>
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            placeholder="Пошук за назвою..."
            style={{ ...inp, minWidth: 180 }}
          />
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <label style={{ fontSize: 12, fontWeight: 600, color: '#757575', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
            Регіон
          </label>
          <select
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            style={{ ...inp, minWidth: 160 }}
          >
            <option value="">Всі регіони</option>
            {regions.map((r) => <option key={r} value={r}>{r}</option>)}
          </select>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <label style={{ fontSize: 12, fontWeight: 600, color: '#757575', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
            Складність від
          </label>
          <input
            type="number"
            min={1}
            max={5}
            value={diffMin}
            onChange={(e) => setDiffMin(Math.max(1, Math.min(5, Number(e.target.value))))}
            style={{ ...inp, width: 90 }}
          />
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <label style={{ fontSize: 12, fontWeight: 600, color: '#757575', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
            Складність до
          </label>
          <input
            type="number"
            min={1}
            max={5}
            value={diffMax}
            onChange={(e) => setDiffMax(Math.max(1, Math.min(5, Number(e.target.value))))}
            style={{ ...inp, width: 90 }}
          />
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <label style={{ fontSize: 12, fontWeight: 600, color: '#757575', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
            Макс. дистанція (км)
          </label>
          <input
            type="number"
            min={1}
            value={maxDist}
            onChange={(e) => setMaxDist(Math.max(1, Number(e.target.value)))}
            style={{ ...inp, width: 120 }}
          />
        </div>

        <div style={{ display: 'flex', gap: 10 }}>
          <button
            onClick={handleSearch}
            style={{
              padding: '9px 24px',
              borderRadius: 8,
              border: 'none',
              background: '#3B5240',
              color: '#fff',
              fontSize: 14,
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            Пошук
          </button>
          <button
            onClick={handleReset}
            style={{
              padding: '9px 20px',
              borderRadius: 8,
              border: '1.5px solid #3B5240',
              background: 'transparent',
              color: '#3B5240',
              fontSize: 14,
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            Скинути
          </button>
        </div>
      </div>

      {/* Map */}
      <div ref={mapRef} style={{ borderRadius: 12, overflow: 'hidden', boxShadow: '0 2px 8px rgba(0,0,0,0.08)', marginBottom: 0, height: 380, position: 'relative', zIndex: 0 }}>
        <MapContainer center={CARPATHIANS} zoom={9} style={{ height: '100%', width: '100%' }}>
          <TileLayer
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          />
          {filtered.map((route) => {
            if (!route.coordinates) return null;
            const isSelected = route.id === selectedId;
            return (
              <Polyline
                key={route.id}
                positions={route.coordinates}
                pathOptions={{
                  color: isSelected ? '#3B5240' : '#1565C0',
                  weight: isSelected ? 6 : 4,
                  opacity: selectedId && !isSelected ? 0.35 : 0.9,
                }}
                eventHandlers={{
                  click: () => handleMapRouteClick(route.id),
                }}
              >
                <Tooltip sticky>{route.name}</Tooltip>
              </Polyline>
            );
          })}
          <FlyToRoute coordinates={selectedRoute?.coordinates ?? null} />
        </MapContainer>
      </div>

      {/* Elevation profile panel */}
      {hasElevation && (
        <div
          ref={chartRef}
          style={{
            background: '#fff',
            borderRadius: '0 0 12px 12px',
            boxShadow: '0 4px 12px rgba(0,0,0,0.10)',
            padding: '16px 24px 20px',
            marginBottom: 24,
            borderTop: '2px solid #e8f5e9',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
            <div>
              <span style={{ fontSize: 11, fontWeight: 600, color: '#3B5240', textTransform: 'uppercase', letterSpacing: '0.6px' }}>
                Висотний профіль
              </span>
              <h3 style={{ margin: '2px 0 0', fontSize: 15, fontWeight: 700, color: '#2A3C2F' }}>
                {selectedRoute!.name}
              </h3>
            </div>
            <button
              onClick={() => setSelectedId(null)}
              style={{
                background: 'none',
                border: 'none',
                cursor: 'pointer',
                fontSize: 20,
                color: '#9e9e9e',
                lineHeight: 1,
                padding: '4px 8px',
                borderRadius: 6,
              }}
              title="Закрити"
            >
              ×
            </button>
          </div>
          <ElevationChart elevationProfile={selectedRoute!.elevation_profile!} />
        </div>
      )}

      {/* Gap when no elevation panel */}
      {!hasElevation && <div style={{ marginBottom: 24 }} />}

      {/* Results */}
      {loading ? (
        <div style={{ textAlign: 'center', padding: 60, color: '#757575' }}>Завантаження...</div>
      ) : filtered.length > 0 ? (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: 16 }}>
          {filtered.map((route) => (
            <div
              key={route.id}
              onClick={() => handleSelectRoute(route.id)}
              style={{
                cursor: 'pointer',
                borderRadius: 12,
                outline: route.id === selectedId ? '2px solid #3B5240' : '2px solid transparent',
                transition: 'outline 0.15s',
              }}
            >
              <RouteCard
                route={route}
                onDetailClick={() => navigate(`/routes/${route.id}`)}
              />
            </div>
          ))}
        </div>
      ) : (
        <div style={{ textAlign: 'center', padding: 60, color: '#757575' }}>
          <div style={{ fontSize: 48, marginBottom: 16 }}>🔍</div>
          <p style={{ fontSize: 16, fontWeight: 500 }}>Маршрутів не знайдено</p>
          <p style={{ fontSize: 13, marginTop: 6 }}>Спробуйте змінити фільтри</p>
        </div>
      )}
    </div>
  );
};

export default RoutesPage;
