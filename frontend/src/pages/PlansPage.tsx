import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  getRoutes, getPlans, getRouteSafety, createPlan, deletePlan, updatePlanStatus, updatePlanNotes, recalculatePlan,
  RouteResponse, PlanResponse, RouteRecommendation, WeatherData,
} from '../api/client';

const SAFETY_CFG: Record<string, { label: string; color: string; bg: string }> = {
  SAFE:      { label: 'Безпечно',   color: '#5A7A3A', bg: '#E8EDD8' },
  CAUTION:   { label: 'Обережно',   color: '#E8953A', bg: '#FFF3E0' },
  DANGEROUS: { label: 'Небезпечно', color: '#D94F3D', bg: '#FFEBEE' },
};

const STATUS_LABELS: Record<string, string> = {
  planned:   'Заплановано',
  completed: 'Завершено',
  cancelled: 'Скасовано',
};

const STATUS_COLORS: Record<string, { color: string; bg: string }> = {
  planned:   { color: '#3B5240', bg: '#D4D9B0' },
  completed: { color: '#5A7A3A', bg: '#E8EDD8' },
  cancelled: { color: '#757575', bg: '#F5F5F5' },
};

const WeatherStrip: React.FC<{ w: WeatherData; label: string; isForecast: boolean }> = ({ w, label, isForecast }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 14, padding: '8px 12px', borderRadius: 8, background: isForecast ? '#E8F4FD' : '#F5F5F5', fontSize: 13, color: '#424242' }}>
    <span style={{ fontWeight: 600, color: '#757575', minWidth: 80 }}>{label}</span>
    <span>🌡 <strong>{w.temp > 0 ? '+' : ''}{w.temp.toFixed(1)}°C</strong></span>
    <span>💨 <strong>{w.wind_speed.toFixed(1)} км/г</strong></span>
    <span>{w.precipitation > 0 ? '🌧' : '☀️'} <strong>{w.precipitation > 0 ? `${w.precipitation.toFixed(1)} мм/год` : 'без опадів'}</strong></span>
  </div>
);

const PlansPage: React.FC = () => {
  const navigate = useNavigate();
  const [routes, setRoutes] = useState<RouteResponse[]>([]);
  const [plans, setPlans] = useState<PlanResponse[]>([]);
  const [loading, setLoading] = useState(true);

  const [routeId, setRouteId] = useState('');
  const [date, setDate] = useState('');
  const [notes, setNotes] = useState('');
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');

  const [safetyRec, setSafetyRec] = useState<RouteRecommendation | null>(null);
  const [safetyLoading, setSafetyLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [editingNotesId, setEditingNotesId] = useState<string | null>(null);
  const [editNotesText, setEditNotesText] = useState('');

  const fetchAll = useCallback(async () => {
    try {
      const [r, p] = await Promise.all([getRoutes(), getPlans()]);
      setRoutes(r);
      setPlans(p);
    } catch {}
    setLoading(false);
  }, []);

  useEffect(() => { fetchAll(); }, [fetchAll]);

  useEffect(() => {
    if (!routeId || !date) { setSafetyRec(null); return; }
    setSafetyLoading(true);
    getRouteSafety(routeId, date)
      .then(setSafetyRec)
      .catch(() => setSafetyRec(null))
      .finally(() => setSafetyLoading(false));
  }, [routeId, date]);

  const handleDelete = async (id: string) => {
    setActionLoading(id + ':delete');
    try {
      await deletePlan(id);
      setPlans((prev) => prev.filter((p) => p.id !== id));
    } catch {}
    setActionLoading(null);
  };

  const handleComplete = async (id: string) => {
    setActionLoading(id + ':complete');
    try {
      const updated = await updatePlanStatus(id, 'completed');
      setPlans((prev) => prev.map((p) => p.id === id ? updated : p));
    } catch {}
    setActionLoading(null);
  };

  const handleRecalculate = async (planId: string) => {
    setActionLoading(planId + ':recalc');
    try {
      const updated = await recalculatePlan(planId);
      setPlans(prev => prev.map(p => p.id === planId ? updated : p));
    } catch {}
    setActionLoading(null);
  };

  const handleSaveNotes = async (planId: string) => {
    setActionLoading(planId + ':notes');
    try {
      const updated = await updatePlanNotes(planId, editNotesText.trim() || null);
      setPlans(prev => prev.map(p => p.id === planId ? updated : p));
      setEditingNotesId(null);
    } catch {}
    setActionLoading(null);
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!routeId || !date) return;
    setSaving(true);
    setSavedMsg('');
    try {
      await createPlan({ route_id: routeId, planned_date: date, notes: notes || undefined });
      setSavedMsg('Похід успішно заплановано!');
      setRouteId(''); setDate(''); setNotes(''); setSafetyRec(null);
      await fetchAll();
    } catch {
      setSavedMsg('Помилка. Спробуйте ще раз.');
    }
    setSaving(false);
  };

  const inp: React.CSSProperties = {
    padding: '10px 14px',
    borderRadius: 8,
    border: '1.5px solid #E0E0E0',
    fontSize: 14,
    outline: 'none',
    width: '100%',
    color: '#212121',
    background: '#fff',
  };

  const routeMap = Object.fromEntries(routes.map((r) => [r.id, r]));

  return (
    <div style={{ maxWidth: 1100, margin: '0 auto', padding: '28px 20px' }}>
      <h1 style={{ fontSize: 24, fontWeight: 700, color: '#212121', marginBottom: 24 }}>
        Планувальник походів
      </h1>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, marginBottom: 32 }}>

        {/* Left: form */}
        <div style={{ background: '#fff', borderRadius: 12, padding: 24, boxShadow: '0 2px 8px rgba(0,0,0,0.08)' }}>
          <h2 style={{ fontSize: 17, fontWeight: 700, color: '#212121', marginBottom: 20 }}>Новий похід</h2>
          <form onSubmit={handleCreate} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <div>
              <label style={{ display: 'block', fontSize: 13, fontWeight: 600, color: '#757575', marginBottom: 6 }}>
                Маршрут
              </label>
              <select value={routeId} onChange={(e) => setRouteId(e.target.value)} required style={inp}>
                <option value="">Оберіть маршрут...</option>
                {routes.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
              </select>
            </div>
            <div>
              <label style={{ display: 'block', fontSize: 13, fontWeight: 600, color: '#757575', marginBottom: 6 }}>
                Дата
              </label>
              <input type="date" value={date} onChange={(e) => setDate(e.target.value)} required style={inp} />
            </div>
            <div>
              <label style={{ display: 'block', fontSize: 13, fontWeight: 600, color: '#757575', marginBottom: 6 }}>
                Нотатки
              </label>
              <textarea
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                rows={3}
                placeholder="Додаткова інформація..."
                style={{ ...inp, resize: 'vertical', lineHeight: 1.5 }}
              />
            </div>
            {savedMsg && (
              <div style={{
                padding: '10px 14px', borderRadius: 8, fontSize: 13,
                background: savedMsg.includes('Помилка') ? '#FFEBEE' : '#E8F5E9',
                color: savedMsg.includes('Помилка') ? '#C62828' : '#2E7D32',
              }}>
                {savedMsg}
              </div>
            )}
            <button
              type="submit"
              disabled={saving || !routeId || !date}
              style={{
                padding: '11px 0', borderRadius: 8, border: 'none',
                background: saving || !routeId || !date ? '#B5C4AA' : '#3B5240',
                color: '#fff', fontSize: 14, fontWeight: 600,
                cursor: saving || !routeId || !date ? 'default' : 'pointer',
              }}
            >
              {saving ? 'Збереження...' : 'Запланувати похід'}
            </button>
          </form>
        </div>

        {/* Right: safety */}
        <div style={{ background: '#fff', borderRadius: 12, padding: 24, boxShadow: '0 2px 8px rgba(0,0,0,0.08)' }}>
          <h2 style={{ fontSize: 17, fontWeight: 700, color: '#212121', marginBottom: 16 }}>Оцінка ризиків</h2>
          {!routeId || !date ? (
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: 200, gap: 12 }}>
              <span style={{ fontSize: 48 }}>🛡️</span>
              <p style={{ fontSize: 14, textAlign: 'center', color: '#9E9E9E' }}>
                Оберіть маршрут і дату для оцінки ризиків
              </p>
            </div>
          ) : safetyLoading ? (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: 200, color: '#757575' }}>
              Аналіз...
            </div>
          ) : safetyRec ? (() => {
            const s = SAFETY_CFG[safetyRec.safety_level];
            const score = Math.round(safetyRec.score * 100);
            const barColor = score >= 80 ? '#4CAF50' : score >= 55 ? '#FF9800' : '#F44336';
            const today = new Date().toISOString().slice(0, 10);
            const isForecast = date > today;
            const routeWeather = safetyRec.weather as WeatherData | null | undefined;
            return (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                {routeWeather && (
                  <div>
                    <p style={{ fontSize: 11, fontWeight: 600, color: isForecast ? '#1565C0' : '#757575', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: 6 }}>
                      {isForecast ? `Прогноз на ${new Date(date).toLocaleDateString('uk-UA')}` : 'Поточна погода'}
                    </p>
                    <WeatherStrip w={routeWeather} label="На маршруті" isForecast={isForecast} />
                  </div>
                )}
                <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                  <span style={{ padding: '6px 16px', borderRadius: 14, fontSize: 13, fontWeight: 600, background: s.bg, color: s.color }}>
                    {s.label}
                  </span>
                  {safetyRec.safety_level !== 'SAFE' && (
                    <span style={{ fontSize: 13, color: '#757575' }}>
                      Індекс ризику: <strong style={{ color: '#212121' }}>{safetyRec.safety_score}</strong>
                    </span>
                  )}
                </div>
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, color: '#757575', marginBottom: 6 }}>
                    <span>Сумісність</span>
                    <span style={{ fontWeight: 700, color: '#212121' }}>{score}%</span>
                  </div>
                  <div style={{ height: 6, background: '#E0E0E0', borderRadius: 3, overflow: 'hidden' }}>
                    <div style={{ height: '100%', width: `${score}%`, background: barColor, borderRadius: 3 }} />
                  </div>
                </div>
                {safetyRec.risks.length > 0 && (
                  <div>
                    <p style={{ fontSize: 13, fontWeight: 600, color: '#212121', marginBottom: 8 }}>Ризики:</p>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                      {safetyRec.risks.map((risk, i) => (
                        <div key={i} style={{ padding: '8px 12px', borderRadius: 8, background: '#FFF3E0', border: '1px solid #FFE0B2', fontSize: 13, color: '#E65100' }}>
                          {risk.message || risk.type}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            );
          })() : (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: 200, color: '#9E9E9E', fontSize: 13 }}>
              Дані недоступні
            </div>
          )}
        </div>
      </div>

      {/* My plans */}
      <h2 style={{ fontSize: 20, fontWeight: 700, color: '#212121', marginBottom: 16 }}>Мої походи</h2>
      {loading ? (
        <div style={{ color: '#757575', padding: 20 }}>Завантаження...</div>
      ) : plans.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 48, color: '#9E9E9E' }}>
          <div style={{ fontSize: 40, marginBottom: 12 }}>🏔️</div>
          <p>Ще немає запланованих походів</p>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {plans.map((plan) => {
            const route = routeMap[plan.route_id];
            const st = STATUS_COLORS[plan.status] ?? STATUS_COLORS.planned;
            const safety = plan.safety_report ? SAFETY_CFG[plan.safety_report.level] : null;
            return (
              <div key={plan.id} style={{ background: '#fff', borderRadius: 12, padding: '16px 20px', boxShadow: '0 2px 8px rgba(0,0,0,0.08)', display: 'flex', flexDirection: 'column', gap: 10 }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
                  <div>
                    <h3 style={{ margin: 0, fontSize: 15, fontWeight: 700, color: '#212121' }}>
                      {route?.name ?? 'Маршрут'}
                    </h3>
                    <p style={{ margin: '3px 0 0', fontSize: 13, color: '#757575' }}>
                      📅 {new Date(plan.planned_date).toLocaleDateString('uk-UA')}
                    </p>
                  </div>
                  <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                    {safety && (
                      <span style={{ padding: '4px 10px', borderRadius: 10, fontSize: 12, fontWeight: 600, background: safety.bg, color: safety.color }}>
                        {safety.label}
                      </span>
                    )}
                    <span style={{ padding: '4px 12px', borderRadius: 10, fontSize: 12, fontWeight: 600, background: st.bg, color: st.color }}>
                      {STATUS_LABELS[plan.status] ?? plan.status}
                    </span>
                  </div>
                </div>
                {plan.safety_report?.weather && (() => {
                  const w = plan.safety_report!.weather as unknown as WeatherData;
                  return (
                    <div style={{ display: 'flex', gap: 14, fontSize: 12, color: '#616161', padding: '6px 10px', borderRadius: 6, background: '#FAFAFA', border: '1px solid #EEEEEE' }}>
                      <span>🌡 {(w.temp ?? 0) > 0 ? '+' : ''}{Number(w.temp ?? 0).toFixed(1)}°C</span>
                      <span>💨 {Number(w.wind_speed ?? 0).toFixed(1)} км/г</span>
                      <span>{(w.precipitation ?? 0) > 0 ? `🌧 ${Number(w.precipitation).toFixed(1)} мм/год` : '☀️ без опадів'}</span>
                    </div>
                  );
                })()}
                {plan.safety_report?.risks && plan.safety_report.risks.length > 0 && (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                    {plan.safety_report.risks.map((risk, i) => (
                      <span key={i} style={{ padding: '2px 10px', borderRadius: 10, fontSize: 11, background: '#FFF3E0', color: '#E65100', border: '1px solid #FFE0B2' }}>
                        {risk.message || risk.type}
                      </span>
                    ))}
                  </div>
                )}
                {editingNotesId === plan.id ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    <textarea
                      value={editNotesText}
                      onChange={e => setEditNotesText(e.target.value)}
                      rows={3}
                      autoFocus
                      placeholder="Додаткова інформація..."
                      style={{
                        padding: '8px 12px', borderRadius: 8,
                        border: '1.5px solid #3B5240', fontSize: 13,
                        resize: 'vertical', outline: 'none',
                        fontFamily: 'inherit', color: '#212121',
                        width: '100%', boxSizing: 'border-box',
                      }}
                    />
                    <div style={{ display: 'flex', gap: 8 }}>
                      <button
                        onClick={() => handleSaveNotes(plan.id)}
                        disabled={actionLoading === plan.id + ':notes'}
                        style={{
                          padding: '6px 16px', borderRadius: 8, border: 'none',
                          background: '#3B5240', color: '#fff',
                          fontSize: 13, fontWeight: 600, cursor: 'pointer',
                        }}
                      >
                        {actionLoading === plan.id + ':notes' ? 'Збереження...' : 'Зберегти'}
                      </button>
                      <button
                        onClick={() => setEditingNotesId(null)}
                        style={{
                          padding: '6px 14px', borderRadius: 8,
                          border: '1.5px solid #E0E0E0', background: 'transparent',
                          fontSize: 13, fontWeight: 600, cursor: 'pointer', color: '#757575',
                        }}
                      >
                        Скасувати
                      </button>
                    </div>
                  </div>
                ) : (
                  <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
                    <p style={{ margin: 0, fontSize: 13, color: plan.notes ? '#757575' : '#BDBDBD', fontStyle: plan.notes ? 'italic' : 'normal', flex: 1 }}>
                      {plan.notes || 'Нотатки відсутні'}
                    </p>
                    <button
                      onClick={() => { setEditingNotesId(plan.id); setEditNotesText(plan.notes ?? ''); }}
                      title="Редагувати нотатки"
                      style={{
                        background: 'none', border: 'none', cursor: 'pointer',
                        fontSize: 14, color: '#BDBDBD', padding: '0 2px', lineHeight: 1,
                        flexShrink: 0,
                      }}
                    >
                      ✏️
                    </button>
                  </div>
                )}
                <div style={{ display: 'flex', gap: 8, marginTop: 4, flexWrap: 'wrap' }}>
                  <button
                    onClick={() => navigate(`/routes/${plan.route_id}`)}
                    style={{
                      padding: '7px 14px', borderRadius: 8, fontSize: 13, fontWeight: 600, cursor: 'pointer',
                      border: '1.5px solid #3B5240', background: 'transparent', color: '#3B5240',
                    }}
                  >
                    Детальніше →
                  </button>
                  <button
                    onClick={() => handleRecalculate(plan.id)}
                    disabled={actionLoading !== null}
                    title="Перерахувати з поточними характеристиками профілю"
                    style={{
                      padding: '7px 14px', borderRadius: 8, border: 'none', fontSize: 13, fontWeight: 600,
                      cursor: actionLoading !== null ? 'default' : 'pointer',
                      background: actionLoading === plan.id + ':recalc' ? '#D4D9B0' : '#E8F0E0',
                      color: '#3B5240',
                    }}
                  >
                    {actionLoading === plan.id + ':recalc' ? '...' : '🔄 Переоцінити'}
                  </button>
                  {plan.status !== 'completed' && (
                    <button
                      onClick={() => handleComplete(plan.id)}
                      disabled={actionLoading !== null}
                      style={{
                        padding: '7px 14px', borderRadius: 8, border: 'none', fontSize: 13, fontWeight: 600, cursor: actionLoading !== null ? 'default' : 'pointer',
                        background: actionLoading === plan.id + ':complete' ? '#C5D9B0' : '#E8F5E9',
                        color: '#2E7D32',
                      }}
                    >
                      {actionLoading === plan.id + ':complete' ? '...' : '✓ Відмітити як пройдений'}
                    </button>
                  )}
                  <button
                    onClick={() => handleDelete(plan.id)}
                    disabled={actionLoading !== null}
                    style={{
                      padding: '7px 14px', borderRadius: 8, border: 'none', fontSize: 13, fontWeight: 600, cursor: actionLoading !== null ? 'default' : 'pointer',
                      background: actionLoading === plan.id + ':delete' ? '#FFCDD2' : '#FFEBEE',
                      color: '#C62828',
                    }}
                  >
                    {actionLoading === plan.id + ':delete' ? '...' : 'Видалити'}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default PlansPage;
