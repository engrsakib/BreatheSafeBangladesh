'use client';

import '../app/dashboard/dashboard.css';
import '../app/dashboard/dashboard-overrides.css';
import '../app/dashboard/history.css';
import { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import dynamic from 'next/dynamic';
import PageLoader from './page-loader';
import HistoricalAirChart from './historical-air-chart';
import RagAssistant from './rag-assistant';

const LocationPicker = dynamic(() => import('./location-picker'), { ssr: false });
const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4010';
const KEY = 'breathesafe.selectedLocation';
const init: RequestInit = { credentials: 'include' };
type Location = { id: number; name: string; city: string; latitude: number; longitude: number };
type AQI = { aqi: number; category: string; pm25: number; source: string; unit: string; freshness: 'fresh' | 'stale'; observed_at: string };
type ForecastItem = { valid_at: string; aqi: number; pm25: number; category: string };
type Forecast = { generated_at: string; model: string; model_version: string; items: ForecastItem[] };
type HistoryPoint = { recorded_at: string; aqi: number; pm25: number | null };
type Point = { latitude: number; longitude: number } | null;

function formatTime(value: string) { return new Date(value).toLocaleString('en-US', { year: 'numeric', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }); }

export default function DashboardClient() {
  const [locations, setLocations] = useState<Location[]>([]);
  const [selected, setSelected] = useState('');
  const [aqi, setAqi] = useState<AQI | null>(null);
  const [forecast, setForecast] = useState<Forecast | null>(null);
  const [history, setHistory] = useState<HistoryPoint[]>([]);
  const [historyError, setHistoryError] = useState('');
  const [point, setPoint] = useState<Point>(null);
  const [role, setRole] = useState('guest');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const [selectedModel, setSelectedModel] = useState('lightgbm');

  useEffect(() => {
    let live = true;
    (async () => {
      const controller = new AbortController();
      const timeout = window.setTimeout(() => controller.abort(), 10000);
      try {
        const auth = await fetch(`${API}/api/v1/auth/me`, { ...init, signal: controller.signal });
        if (!auth.ok) { if (live) setLoading(false); window.location.replace('/login'); return; }
        const me = await auth.json();
        const [all, saved] = await Promise.all([fetch(`${API}/api/v1/locations`, { ...init, signal: controller.signal }), fetch(`${API}/api/v1/locations/me/saved`, { ...init, signal: controller.signal })]);
        if (!all.ok || !saved.ok) throw new Error('locations');
        const values = [...new Map([...await all.json(), ...await saved.json()].map((item: Location) => [item.id, item])).values()];
        if (!live) return;
        setRole(me.user.role); setLocations(values);
        const stored = sessionStorage.getItem(KEY) || localStorage.getItem(KEY);
        setSelected([stored, me.saved_location_id?.toString(), values[0]?.id?.toString()].find((id) => id && values.some((item) => String(item.id) === id)) || '');
      } catch { if (live) { setError('Could not connect to the BreatheSafe API. Try again shortly.'); setLoading(false); } }
      finally { window.clearTimeout(timeout); if (live) setLoading(false); }
    })();
    return () => { live = false; };
  }, []);

  useEffect(() => {
    if (!selected) { setAqi(null); setForecast(null); setHistory([]); return; }
    sessionStorage.setItem(KEY, selected); localStorage.setItem(KEY, selected);
    let live = true;
    (async () => {
      setRefreshing(true); setError(''); setHistoryError('');
      try {
        const [air, next, historyResponse] = await Promise.all([fetch(`${API}/api/v1/locations/${selected}/air-quality/current`, init), fetch(`${API}/api/v1/locations/${selected}/forecast?hours=6&model=${encodeURIComponent(selectedModel)}`, init), fetch(`${API}/api/v1/locations/${selected}/air-quality/history?hours=24`, init)]);
        if (!live) return;
        if (air.ok) setAqi(await air.json()); else setError('Current air-quality data is temporarily unavailable.');
        if (next.ok) setForecast(await next.json()); else setError((current) => current || 'Forecast data is temporarily unavailable.');
        if (historyResponse.ok) { const payload = await historyResponse.json(); setHistory(Array.isArray(payload) ? payload : payload.readings || payload.items || []); }
        else setHistoryError('Historical readings are not available for this location yet.');
      } catch { if (live) setError('Could not refresh this location. Existing readings are still shown.'); }
      finally { if (live) setRefreshing(false); }
    })();
    return () => { live = false; };
  }, [selected, refreshKey, selectedModel]);

  async function savePoint() {
    if (!point) return; setSaving(true);
    try {
      const response = await fetch(`${API}/api/v1/locations/me/custom`, { method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: `Pinned location ${point.latitude.toFixed(3)}, ${point.longitude.toFixed(3)}`, city: 'Bangladesh', ...point }) });
      if (!response.ok) throw new Error('save');
      const data = await response.json(); setLocations((items) => [...items, data.location]); setSelected(String(data.location.id)); setPoint(null);
    } catch { setError('Could not save this location. Please try again.'); }
    finally { setSaving(false); }
  }
  async function logout() { await fetch(`${API}/api/v1/auth/logout`, { method: 'POST', credentials: 'include' }); window.location.href = '/login'; }

  const location = locations.find((item) => String(item.id) === selected);
  const firstForecast = forecast?.items[0];
  const forecastDelta = useMemo(() => firstForecast && aqi ? Math.round(firstForecast.aqi - aqi.aqi) : null, [firstForecast, aqi]);
  if (loading) return <PageLoader />;

  return <main className="dashboard-shell"><div className="container dashboard-container">
    <header className="dashboard-header"><div><span className="eyebrow">Workspace / Bangladesh</span><h1>Your air, clearly.</h1><p>Read the latest signal, compare it with the local pattern, and see what the next few hours suggest.</p></div><button className="btn btn-secondary" onClick={logout}>Log out</button></header>
    {error && <div className="dashboard-alert" role="alert"><strong>Data update paused</strong><span>{error}</span></div>}
    {aqi?.freshness === 'stale' && <div className="dashboard-alert dashboard-alert-stale" role="status"><strong>Older reading</strong><span>This reading is stale. Treat it as context until a fresher observation arrives.</span></div>}
    <section className="dashboard-overview"><div className="location-card"><div className="card-kicker">Selected location</div><h2>{location?.name || 'Choose a location'}</h2><select className="input location-select" value={selected} onChange={(event) => setSelected(event.target.value)} aria-label="Selected location"><option value="">Choose a saved location</option>{locations.map((item) => <option key={item.id} value={item.id}>{item.name}, {item.city}</option>)}</select><button className="btn btn-light" onClick={() => setRefreshKey((value) => value + 1)} disabled={!selected || refreshing}>{refreshing ? 'Refreshing...' : 'Refresh location'}</button><div className="location-meta">{location && `${location.latitude.toFixed(4)}° N · ${location.longitude.toFixed(4)}° E`}</div></div><div className="aqi-card">{aqi ? <><div className="aqi-card-top"><span>Current AQI</span><span className={`status-dot status-${aqi.freshness}`}>{aqi.freshness}</span></div><strong>{Math.round(aqi.aqi)}</strong><div className="aqi-category">{aqi.category}</div><div className="aqi-details">PM2.5 {aqi.pm25} {aqi.unit}<br />{aqi.source} · observed {formatTime(aqi.observed_at)}</div></> : <><span>Current AQI</span><strong>—</strong><div className="aqi-category">No current reading</div><div className="aqi-details">Choose a location with available observations.</div></>}</div></section>
    <section className="picker-section"><div className="section-heading-inline"><div><span className="eyebrow">Location picker</span><h2>Choose and pin a place</h2><p>Search, select a district or উপজেলা, then pin only when ready.</p></div>{point && <button className="btn btn-primary" onClick={savePoint} disabled={saving}>{saving ? 'Saving...' : 'Save this pin'}</button>}</div><div className="picker-layout"><LocationPicker value={point} onChange={setPoint} /><div className="picker-side"><span className="card-kicker">Preview</span><strong>{point ? 'Ready to pin' : 'No pin selected'}</strong><p>{point ? 'Press Save this pin to add it to your workspace.' : 'Search or choose an area on the map first.'}</p></div></div></section>
    <HistoricalAirChart points={history} currentAqi={aqi?.aqi} currentPm25={aqi?.pm25} loading={refreshing} error={historyError} />
    <RagAssistant />
    <section className="forecast-section"><div className="section-heading-inline"><div><span className="eyebrow">Next six hours</span><h2>Forecast, with context</h2><p>Compare the first forecast step with the latest observation; later steps show direction, not a guarantee.</p></div><div className="forecast-model-control"><label htmlFor="forecast-model">Forecast model</label><select id="forecast-model" className="model-select" value={selectedModel} onChange={event=>setSelectedModel(event.target.value)}><option value="lightgbm">LightGBM · production</option><option value="random_forest">Random Forest · research</option><option value="gru">GRU · research</option><option value="lstm">LSTM · research</option><option value="tcn">TCN · research</option></select>{forecast && <span className="model-chip">{forecast.model} · {forecast.model_version}</span>}</div></div>{forecast ? <><div className="forecast-provenance"><span>Generated {formatTime(forecast.generated_at)}</span><span>Source: {forecast.model === 'lightgbm' ? 'production model artifact' : 'validated research artifact'}</span>{forecastDelta !== null && <strong>{forecastDelta === 0 ? 'First step is steady' : `${forecastDelta > 0 ? '+' : ''}${forecastDelta} AQI vs current`}</strong>}</div><div className="forecast-row">{forecast.items.map((item) => <div className="forecast-item" key={item.valid_at}><small>{new Date(item.valid_at).toLocaleTimeString('en-BD', { hour: 'numeric' })}</small><strong>{Math.round(item.aqi)}</strong><span className="tag">{item.category}</span><small>{item.pm25.toFixed(1)} µg/m³</small></div>)}</div></> : <div className="empty-forecast"><strong>Forecast unavailable</strong><span>There is no verified forecast for this location right now.</span></div>}</section>
    <footer className="dashboard-footer"><span>Signed in as {role}</span><nav aria-label="Dashboard footer navigation"><Link href="/about">How it works</Link><Link href="/learn">Air quality school</Link><Link href="/">Back home</Link></nav></footer>
  </div></main>;
}
