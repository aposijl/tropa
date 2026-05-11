import React, { useState } from 'react';
import { RouteResponse, RouteRecommendation, ScoreComponent, createPlan } from '../api/client';

interface RouteCardProps {
  route: RouteResponse | RouteRecommendation;
  savedDate?: string;
  onPlanSaved?: () => void;
  onDetailClick?: () => void;
}

const isRec = (r: RouteResponse | RouteRecommendation): r is RouteRecommendation =>
  'score' in r;

const SAFETY: Record<string, { label: string; color: string; bg: string }> = {
  SAFE:      { label: 'Безпечно',   color: '#5A7A3A', bg: '#E8EDD8' },
  CAUTION:   { label: 'Обережно',   color: '#E8953A', bg: '#FFF3E0' },
  DANGEROUS: { label: 'Небезпечно', color: '#D94F3D', bg: '#FFEBEE' },
};

const formatDuration = (days: number | null | undefined): string | null => {
  if (days === null || days === undefined) return null;
  if (days >= 1) return `${days % 1 === 0 ? days : days.toFixed(1)} дн.`;
  return `${Math.round(days * 24)} год`;
};

const componentColor = (score: number) =>
  score >= 0.8 ? '#4CAF50' : score >= 0.5 ? '#FF9800' : '#F44336';

const RouteCard: React.FC<RouteCardProps> = ({ route, savedDate, onPlanSaved, onDetailClick }) => {
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [showBreakdown, setShowBreakdown] = useState(false);

  const rec = isRec(route) ? route : null;
  const scorePercent = rec ? Math.round(rec.score * 100) : null;
  const safety = rec ? SAFETY[rec.safety_level] : null;

  const barColor =
    scorePercent === null ? '#3B5240'
    : scorePercent >= 80 ? '#4CAF50'
    : scorePercent >= 55 ? '#FF9800'
    : '#F44336';

  const handleSave = async () => {
    if (!savedDate || saving || saved) return;
    setSaving(true);
    try {
      await createPlan({ route_id: route.id, planned_date: savedDate });
      setSaved(true);
      onPlanSaved?.();
    } catch {}
    setSaving(false);
  };

  const dur = formatDuration(route.duration_days);

  return (
    <div style={{
      background: '#fff',
      borderRadius: 12,
      padding: 20,
      boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
      display: 'flex',
      flexDirection: 'column',
      gap: 12,
    }}>
      <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700, color: '#212121', lineHeight: 1.3 }}>
        {route.name}
      </h3>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 14, fontSize: 13, color: '#757575' }}>
        {route.distance_km != null && <span>📏 {route.distance_km} км</span>}
        {route.elevation_gain != null && <span>⬆️ {route.elevation_gain} м</span>}
        {route.difficulty != null && <span>⭐ {route.difficulty}/5</span>}
        {dur && <span>🕐 {dur}</span>}
      </div>

      {rec && safety && (
        <>
          <div>
            <span style={{
              display: 'inline-block',
              padding: '4px 12px',
              borderRadius: 12,
              fontSize: 12,
              fontWeight: 600,
              background: safety.bg,
              color: safety.color,
            }}>
              {safety.label}
            </span>
          </div>

          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
              <button
                onClick={() => setShowBreakdown(v => !v)}
                style={{
                  background: 'none', border: 'none', padding: 0, cursor: 'pointer',
                  fontSize: 12, color: '#757575', display: 'flex', alignItems: 'center', gap: 4,
                }}
              >
                <span>Сумісність</span>
                <span style={{ fontSize: 10 }}>{showBreakdown ? '▲' : '▼'}</span>
              </button>
              <span style={{ fontSize: 12, fontWeight: 700, color: '#212121' }}>{scorePercent}%</span>
            </div>
            <div style={{ height: 6, background: '#E0E0E0', borderRadius: 3, overflow: 'hidden' }}>
              <div style={{
                height: '100%',
                width: `${scorePercent}%`,
                background: barColor,
                borderRadius: 3,
                transition: 'width 0.4s ease',
              }} />
            </div>

            {showBreakdown && (rec.score_breakdown ?? []).length > 0 && (
              <div style={{ marginTop: 10, display: 'flex', flexDirection: 'column', gap: 8 }}>
                {(rec.score_breakdown ?? []).map((c: ScoreComponent) => (
                  <div key={c.label}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 3 }}>
                      <span style={{ fontSize: 11, fontWeight: 600, color: '#424242' }}>{c.label}</span>
                      <span style={{ fontSize: 11, fontWeight: 700, color: componentColor(c.score) }}>
                        {Math.round(c.score * 100)}%
                      </span>
                    </div>
                    <div style={{ height: 4, background: '#E0E0E0', borderRadius: 2, overflow: 'hidden', marginBottom: 3 }}>
                      <div style={{
                        height: '100%',
                        width: `${Math.round(c.score * 100)}%`,
                        background: componentColor(c.score),
                        borderRadius: 2,
                        transition: 'width 0.4s ease',
                      }} />
                    </div>
                    <span style={{ fontSize: 11, color: '#757575' }}>{c.explanation}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {rec.risks.length > 0 && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {rec.risks.map((risk, i) => (
                <span key={i} style={{
                  padding: '3px 10px',
                  borderRadius: 10,
                  fontSize: 11,
                  background: '#FFF3E0',
                  color: '#E65100',
                  border: '1px solid #FFE0B2',
                }}>
                  {risk.message || risk.type}
                </span>
              ))}
            </div>
          )}
        </>
      )}

      {savedDate && (
        <button
          onClick={handleSave}
          disabled={saving || saved}
          style={{
            marginTop: 4,
            padding: '9px 0',
            borderRadius: 8,
            border: 'none',
            background: saved ? '#E0E0E0' : '#3B5240',
            color: saved ? '#757575' : '#fff',
            fontSize: 13,
            fontWeight: 600,
            cursor: saved || saving ? 'default' : 'pointer',
            transition: 'background 0.15s',
          }}
        >
          {saved ? '✓ Збережено' : saving ? 'Збереження...' : 'Зберегти план'}
        </button>
      )}

      {onDetailClick && (
        <button
          onClick={(e) => { e.stopPropagation(); onDetailClick(); }}
          style={{
            marginTop: 4,
            padding: '9px 0',
            borderRadius: 8,
            border: '1.5px solid #3B5240',
            background: 'transparent',
            color: '#3B5240',
            fontSize: 13,
            fontWeight: 600,
            cursor: 'pointer',
            transition: 'background 0.15s, color 0.15s',
            width: '100%',
          }}
        >
          Детальніше →
        </button>
      )}
    </div>
  );
};

export default RouteCard;
