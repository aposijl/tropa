import React, { useState, useEffect } from 'react';
import { getProfile, updateProfile } from '../api/client';

const LEVEL_LABELS = ['', 'Новачок', 'Початківець', 'Середній', 'Досвідчений', 'Експерт'];

const FITNESS_HINTS: Record<number, string> = {
  1: 'Рідкі прогулянки, низька витривалість — маршрути до 8 км',
  2: 'Помірна активність, базова форма — маршрути до 12 км',
  3: 'Регулярні тренування, добра витривалість — маршрути до 20 км',
  4: 'Серйозна підготовка, гірські маршрути — до 30 км',
  5: 'Відмінна форма, будь-які маршрути без обмежень',
};

const EXPERIENCE_HINTS: Record<number, string> = {
  1: 'Перший похід або одиничний досвід',
  2: 'До 5 походів, прості маршрути',
  3: '5–20 походів, є досвід у горах',
  4: '20–50 походів, впевнений турист',
  5: 'Понад 50 походів, ветеран',
};

const EQUIPMENT_ITEMS = [
  { key: 'Трекінгові палиці', label: 'Трекінгові палиці' },
  { key: 'Ліхтар',            label: 'Ліхтар' },
  { key: 'Намет',             label: 'Намет' },
  { key: 'Спальний мішок',    label: 'Спальний мішок' },
  { key: 'Навігатор',         label: 'Навігатор' },
  { key: 'Кішки',             label: 'Кішки' },
  { key: 'Льодоруб',          label: 'Льодоруб' },
  { key: 'Каска',             label: 'Каска' },
];

const REGIONS = ['Чорногірський хребет', 'Горгани', 'Свидовець', 'Мармароси', 'Бескиди'];
const REGIONS_KEY = 'tropa_fav_regions';

const ProfilePage: React.FC = () => {
  const [fitness, setFitness] = useState(3);
  const [experience, setExperience] = useState(2);
  const [maxDist, setMaxDist] = useState(20);
  const [maxElev, setMaxElev] = useState(1000);
  const [age, setAge] = useState(25);
  const [equipment, setEquipment] = useState<string[]>([]);
  const [favRegions, setFavRegions] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState('');

  useEffect(() => {
    getProfile()
      .then((p) => {
        setFitness(p.fitness_level ?? 3);
        setExperience(Math.min(5, Math.max(1, p.experience_hikes ?? 2)));
        setMaxDist(p.max_distance_km ?? 20);
        setMaxElev(p.max_elevation_gain ?? 1000);
        setAge(p.age ?? 25);
        // keep only keys that exist in current EQUIPMENT_ITEMS (filter stale English keys)
        const validKeys = new Set(EQUIPMENT_ITEMS.map((e) => e.key));
        setEquipment((p.equipment ?? []).filter((k) => validKeys.has(k)));
      })
      .catch(() => {})
      .finally(() => setLoading(false));

    try {
      const saved = localStorage.getItem(REGIONS_KEY);
      if (saved) setFavRegions(JSON.parse(saved));
    } catch {}
  }, []);

  const toggleEquipment = (key: string) =>
    setEquipment((prev) => prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]);

  const toggleRegion = (r: string) =>
    setFavRegions((prev) => prev.includes(r) ? prev.filter((x) => x !== r) : [...prev, r]);

  const handleSave = async () => {
    setSaving(true); setMsg('');
    try {
      await updateProfile({ fitness_level: fitness, experience_hikes: experience, max_distance_km: maxDist, max_elevation_gain: maxElev, age, equipment });
      localStorage.setItem(REGIONS_KEY, JSON.stringify(favRegions));
      setMsg('Профіль збережено!');
    } catch {
      setMsg('Помилка збереження. Спробуйте ще раз.');
    }
    setSaving(false);
  };

  const cardStyle: React.CSSProperties = {
    background: '#fff',
    borderRadius: 12,
    padding: '24px 28px',
    boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
    marginBottom: 20,
  };

  const sectionLabel: React.CSSProperties = {
    fontSize: 12,
    fontWeight: 600,
    color: '#757575',
    textTransform: 'uppercase',
    letterSpacing: '0.5px',
  };

  const inp: React.CSSProperties = {
    padding: '10px 14px',
    borderRadius: 8,
    border: '1.5px solid #E0E0E0',
    fontSize: 14,
    outline: 'none',
    width: '100%',
    color: '#212121',
  };

  if (loading) return (
    <div style={{ display: 'flex', justifyContent: 'center', padding: 60, color: '#757575' }}>
      Завантаження...
    </div>
  );

  const LevelBadge = ({ val }: { val: number }) => (
    <span style={{ padding: '3px 12px', borderRadius: 10, background: '#D4D9B0', color: '#3B5240', fontSize: 13, fontWeight: 600 }}>
      {LEVEL_LABELS[val]}
    </span>
  );

  return (
    <div style={{ maxWidth: 720, margin: '0 auto', padding: '28px 20px' }}>
      <h1 style={{ fontSize: 24, fontWeight: 700, color: '#212121', marginBottom: 24 }}>Мій профіль</h1>

      {/* Fitness */}
      <div style={cardStyle}>
        <h2 style={{ fontSize: 17, fontWeight: 700, color: '#212121', marginBottom: 24 }}>Фізична підготовка</h2>

        <div style={{ marginBottom: 24 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
            <span style={sectionLabel}>Рівень фітнесу</span>
            <LevelBadge val={fitness} />
          </div>
          <input type="range" min={1} max={5} value={fitness} onChange={(e) => setFitness(Number(e.target.value))} />
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, color: '#BDBDBD', marginTop: 4 }}>
            {[1,2,3,4,5].map((n) => <span key={n}>{n}</span>)}
          </div>
          <p style={{ fontSize: 12, color: '#757575', marginTop: 8, fontStyle: 'italic' }}>
            {FITNESS_HINTS[fitness]}
          </p>
        </div>

        <div style={{ marginBottom: 24 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
            <span style={sectionLabel}>Досвід</span>
            <LevelBadge val={experience} />
          </div>
          <input type="range" min={1} max={5} value={experience} onChange={(e) => setExperience(Number(e.target.value))} />
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, color: '#BDBDBD', marginTop: 4 }}>
            {[1,2,3,4,5].map((n) => <span key={n}>{n}</span>)}
          </div>
          <p style={{ fontSize: 12, color: '#757575', marginTop: 8, fontStyle: 'italic' }}>
            {EXPERIENCE_HINTS[experience]}
          </p>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          <div>
            <label style={{ ...sectionLabel, display: 'block', marginBottom: 6 }}>Макс. дистанція (км)</label>
            <input type="number" min={1} value={maxDist} onChange={(e) => setMaxDist(Math.max(1, Number(e.target.value)))} style={inp} />
          </div>
          <div>
            <label style={{ ...sectionLabel, display: 'block', marginBottom: 6 }}>Макс. набір висоти (м)</label>
            <input type="number" min={0} value={maxElev} onChange={(e) => setMaxElev(Math.max(0, Number(e.target.value)))} style={inp} />
          </div>
        </div>
      </div>

      {/* Equipment */}
      <div style={cardStyle}>
        <h2 style={{ fontSize: 17, fontWeight: 700, color: '#212121', marginBottom: 20 }}>Спорядження</h2>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
          {EQUIPMENT_ITEMS.map(({ key, label }) => {
            const checked = equipment.includes(key);
            return (
              <label key={key} style={{
                display: 'flex', alignItems: 'center', gap: 10, cursor: 'pointer',
                fontSize: 14, color: '#212121', padding: '9px 12px', borderRadius: 8,
                border: `1.5px solid ${checked ? '#3B5240' : '#E0E0E0'}`,
                background: checked ? '#D4D9B0' : '#fff',
                transition: 'all 0.15s',
              }}>
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={() => toggleEquipment(key)}
                  style={{ accentColor: '#3B5240', width: 16, height: 16 }}
                />
                {label}
              </label>
            );
          })}
        </div>
      </div>

      {/* Favorite regions */}
      <div style={cardStyle}>
        <h2 style={{ fontSize: 17, fontWeight: 700, color: '#212121', marginBottom: 20 }}>Улюблені регіони</h2>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
          {REGIONS.map((region) => {
            const active = favRegions.includes(region);
            return (
              <button
                key={region}
                onClick={() => toggleRegion(region)}
                style={{
                  padding: '8px 18px', borderRadius: 20, cursor: 'pointer', fontSize: 14,
                  border: `1.5px solid ${active ? '#3B5240' : '#E0E0E0'}`,
                  background: active ? '#3B5240' : '#fff',
                  color: active ? '#fff' : '#757575',
                  fontWeight: active ? 600 : 400,
                  transition: 'all 0.15s',
                }}
              >
                {region}
              </button>
            );
          })}
        </div>
      </div>

      {msg && (
        <div style={{
          marginBottom: 16, padding: '12px 16px', borderRadius: 8, fontSize: 14,
          background: msg.includes('Помилка') ? '#FFEBEE' : '#E8F5E9',
          color: msg.includes('Помилка') ? '#C62828' : '#2E7D32',
        }}>
          {msg}
        </div>
      )}

      <button
        onClick={handleSave}
        disabled={saving}
        style={{
          width: '100%', padding: '13px 0', borderRadius: 10, border: 'none',
          background: saving ? '#B5C4AA' : '#3B5240',
          color: '#fff', fontSize: 15, fontWeight: 700,
          cursor: saving ? 'default' : 'pointer',
          transition: 'background 0.15s',
        }}
      >
        {saving ? 'Збереження...' : 'Зберегти профіль'}
      </button>
    </div>
  );
};

export default ProfilePage;
