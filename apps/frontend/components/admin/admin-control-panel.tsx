'use client';

import Link from 'next/link';
import { useEffect, useMemo, useState } from 'react';

type UserStatus = 'Active' | 'Trial' | 'Paused';
type Plan = 'Free' | 'Pro' | 'Team';
type User = { name: string; email: string; location: string; plan: Plan; status: UserStatus; coupon: string; lastSeen: string; initials: string };

const users: User[] = [
  { name: 'Nusrat Jahan', email: 'nusrat@example.com', location: 'Dhaka', plan: 'Pro', status: 'Active', coupon: 'WELCOME100', lastSeen: '2 min ago', initials: 'NJ' },
  { name: 'Arif Rahman', email: 'arif@example.com', location: 'Chattogram', plan: 'Team', status: 'Active', coupon: 'TEAM-BD', lastSeen: '18 min ago', initials: 'AR' },
  { name: 'Sadia Ahmed', email: 'sadia@example.com', location: 'Sylhet', plan: 'Free', status: 'Trial', coupon: 'LAUNCHFREE', lastSeen: '1 hr ago', initials: 'SA' },
  { name: 'Tanvir Hasan', email: 'tanvir@example.com', location: 'Rajshahi', plan: 'Pro', status: 'Paused', coupon: '—', lastSeen: 'Yesterday', initials: 'TH' },
  { name: 'Maliha Chowdhury', email: 'maliha@example.com', location: 'Dhaka', plan: 'Free', status: 'Active', coupon: 'WELCOME100', lastSeen: 'Yesterday', initials: 'MC' },
];

type RegisteredModel = { model: string; model_version: string; target: string; feature_count: number; training_rows?: number | null; seed?: number | null; status: string };
type ModelComparison = { active_model: string; active_model_version: string; metrics_available: boolean; items: Array<Record<string, unknown>>; source?: string; health?: string; message?: string };

const apiBase = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4010';

function Badge({ children, tone = 'neutral' }: { children: React.ReactNode; tone?: string }) {
  const colors: Record<string, React.CSSProperties> = { active: { background: '#e1f7ea', color: '#087f62' }, trial: { background: '#fff0d1', color: '#8a640b' }, paused: { background: '#fbe8e5', color: '#ba5545' }, best: { background: '#d9f4e7', color: '#087f62' }, good: { background: '#e7edff', color: '#4167b1' }, neutral: { background: '#edf3ef', color: '#647977' } };
  return <span style={{ ...styles.badge, ...(colors[tone] || colors.neutral) }}>{children}</span>;
}

export function AdminControlPanel() {
  const [query, setQuery] = useState('');
  const [plan, setPlan] = useState<'All' | Plan>('All');
  const [status, setStatus] = useState<'All' | UserStatus>('All');
  const [activeTab, setActiveTab] = useState<'users' | 'models'>('users');
  const [registeredModels, setRegisteredModels] = useState<RegisteredModel[]>([]);
  const [comparison, setComparison] = useState<ModelComparison | null>(null);
  const [modelLoading, setModelLoading] = useState(false);
  const [modelError, setModelError] = useState('');
  const filteredUsers = useMemo(() => users.filter((user) => `${user.name} ${user.email} ${user.location}`.toLowerCase().includes(query.toLowerCase()) && (plan === 'All' || user.plan === plan) && (status === 'All' || user.status === status)), [plan, query, status]);
  const reset = () => { setQuery(''); setPlan('All'); setStatus('All'); };

  useEffect(() => {
    if (activeTab !== 'models') return;
    let cancelled = false;
    setModelLoading(true);
    setModelError('');
    Promise.all([
      fetch(`${apiBase}/api/v1/models`).then((response) => { if (!response.ok) throw new Error('Could not load the model registry.'); return response.json(); }),
      fetch(`${apiBase}/api/v1/models/comparison`).then((response) => { if (!response.ok) throw new Error('Could not load model comparison.'); return response.json(); }),
    ])
      .then(([registry, comparisonResponse]) => {
        if (cancelled) return;
        setRegisteredModels(Array.isArray(registry.items) ? registry.items : []);
        setComparison(comparisonResponse);
      })
      .catch((error: Error) => { if (!cancelled) setModelError(error.message); })
      .finally(() => { if (!cancelled) setModelLoading(false); });
    return () => { cancelled = true; };
  }, [activeTab]);

  return <main style={styles.page}><div className="container">
    <header style={styles.header}><div><Link href="/" className="brand"><span className="brand-mark">◌</span><span>BreatheSafe</span></Link><p className="eyebrow" style={{ marginTop: 36 }}>Operations console</p><h1 style={styles.title}>Keep every workspace <em style={styles.emphasis}>safe &amp; useful.</em></h1><p className="hero-copy" style={{ maxWidth: 650 }}>Manage members, launch access, and model readiness from one focused control room.</p></div><div style={styles.headerActions}><span style={styles.live}><span style={styles.liveDot} /> Systems healthy</span><Link href="/" className="btn btn-secondary">← User view</Link></div></header>
    <section className="stats" style={{ marginBottom: 24 }}><Metric label="Total members" value="1,284" note="+12% this month" accent /><Metric label="Paid workspaces" value="318" note="24 new this week" /><Metric label="Coupon redemptions" value="742" note="58% of signups" /><Metric label="Best model R²" value="0.964" note="LightGBM · hourly" /></section>
    <section style={styles.panel}><div style={styles.panelTop}><div><p className="eyebrow">Control center</p><h2 style={styles.panelTitle}>Members &amp; access</h2></div><div style={styles.tabBar}><button className={activeTab === 'users' ? 'btn btn-primary' : 'btn btn-quiet'} onClick={() => setActiveTab('users')}>Users</button><button className={activeTab === 'models' ? 'btn btn-primary' : 'btn btn-quiet'} onClick={() => setActiveTab('models')}>Models</button></div></div>
      {activeTab === 'users' ? <><div style={styles.filters}><input aria-label="Search users" className="input" style={styles.search} value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search name, email or city" /><select aria-label="Filter by plan" className="input" style={styles.select} value={plan} onChange={(event) => setPlan(event.target.value as 'All' | Plan)}><option>All</option><option>Free</option><option>Pro</option><option>Team</option></select><select aria-label="Filter by status" className="input" style={styles.select} value={status} onChange={(event) => setStatus(event.target.value as 'All' | UserStatus)}><option>All</option><option>Active</option><option>Trial</option><option>Paused</option></select></div>{filteredUsers.length ? <div style={styles.tableWrap}><table style={styles.table}><thead><tr><th>User</th><th>Location</th><th>Subscription</th><th>Coupon</th><th>Last seen</th><th /></tr></thead><tbody>{filteredUsers.map((user) => <tr key={user.email}><td><div style={styles.userCell}><span style={styles.avatar}>{user.initials}</span><span><strong>{user.name}</strong><small>{user.email}</small></span></div></td><td>{user.location}</td><td><div style={styles.stack}><Badge tone={user.status.toLowerCase()}>{user.status}</Badge><span style={{ fontSize: 12, color: '#647977' }}>{user.plan} plan</span></div></td><td><code style={styles.coupon}>{user.coupon}</code></td><td style={{ color: '#647977', fontSize: 13 }}>{user.lastSeen}</td><td><button className="btn btn-quiet" aria-label={`Open ${user.name}`}>•••</button></td></tr>)}</tbody></table></div> : <EmptyState query={query} onClear={reset} />}</> : <ModelSummary models={registeredModels} comparison={comparison} loading={modelLoading} error={modelError} />}
    </section>
    <section style={styles.bottomGrid}><div style={styles.insightCard}><p className="eyebrow">Launch offer</p><h3 style={styles.cardTitle}>Free access is converting well.</h3><p style={styles.muted}>Your launch coupon is active across new guest workspaces. Keep an eye on upgrades after the first forecast is viewed.</p><div style={styles.progress}><span /></div><div style={styles.progressMeta}><span>742 redeemed</span><span>1,000 limit</span></div></div><div style={styles.insightCard}><p className="eyebrow">Admin note</p><h3 style={styles.cardTitle}>One calm action at a time.</h3><p style={styles.muted}>Use filters to inspect account health. Destructive actions are intentionally unavailable until the API permission layer is connected.</p><Link href="/learn" className="btn btn-secondary">Read product guide →</Link></div></section>
  </div></main>;
}

function Metric({ label, value, note, accent = false }: { label: string; value: string; note: string; accent?: boolean }) { return <section className={`stat-card${accent ? ' accent' : ''}`}><span>{label}</span><strong>{value}</strong><small>{note}</small></section>; }
function EmptyState({ query, onClear }: { query: string; onClear: () => void }) { return <div style={styles.empty}><div style={styles.emptyIcon}>⌕</div><h3 style={styles.cardTitle}>No members found</h3><p style={styles.muted}>{query ? `Nothing matched “${query}”. Try another search or reset the filters.` : 'No members match these filters yet.'}</p><button className="btn btn-secondary" onClick={onClear}>Reset filters</button></div>; }
function ModelSummary({ models, comparison, loading, error }: { models: RegisteredModel[]; comparison: ModelComparison | null; loading: boolean; error: string }) {
  if (loading) return <div style={styles.empty}><h3 style={styles.cardTitle}>Loading model registry…</h3><p style={styles.muted}>Reading the active model and comparison endpoints.</p></div>;
  if (error) return <div style={styles.empty}><h3 style={styles.cardTitle}>Model data unavailable</h3><p style={styles.muted}>{error}</p></div>;
  const active = models.find((model) => model.status === 'active') || models[0];
  return <div style={styles.tableWrap}><div style={styles.modelIntro}><div><h3 style={styles.cardTitle}>Model comparison</h3><p style={styles.muted}>{comparison?.message || 'Registry and validation summary for the active forecast model.'}</p></div><Badge tone={comparison?.metrics_available ? 'best' : 'neutral'}>{comparison?.metrics_available ? `${comparison.items.length} results` : 'Metrics unavailable'}</Badge></div>{comparison?.metrics_available && comparison.items.length ? <table style={styles.table}><thead><tr><th>Model</th><th>MAE</th><th>RMSE</th><th>R²</th><th>Role</th></tr></thead><tbody>{comparison.items.map((item, index) => { const metrics = item.metrics as Record<string, number> | undefined; const name = String(item.model || item.name || index); const activeModel = name.toLowerCase() === comparison.active_model.toLowerCase(); return <tr key={name}><td><strong>{name}</strong><small>{String(item.evaluation || '')}</small></td><td>{metrics ? `${metrics.mae_mean.toFixed(2)} ± ${metrics.mae_std.toFixed(2)}` : '—'}</td><td>{metrics ? `${metrics.rmse_mean.toFixed(2)} ± ${metrics.rmse_std.toFixed(2)}` : '—'}</td><td>{metrics ? `${metrics.r2_mean.toFixed(3)} ± ${metrics.r2_std.toFixed(3)}` : '—'}</td><td><Badge tone={activeModel ? 'best' : 'neutral'}>{activeModel ? 'Active' : 'Candidate'}</Badge></td></tr>; })}</tbody></table> : <div style={styles.registry}><p className="eyebrow">Active registry entry</p>{active ? <><strong>{active.model} · {active.model_version}</strong><span>{active.target} · {active.feature_count} features · {active.status}</span></> : <span>No registered models returned.</span>}</div>}</div>;
}

const styles: Record<string, React.CSSProperties> = { page: { minHeight: '100vh', padding: '34px 0 80px', background: 'radial-gradient(circle at 85% 0%, #d9f4e7 0, transparent 28%), #f4f8f5' }, header: { display: 'flex', justifyContent: 'space-between', alignItems: 'end', gap: 30, padding: '10px 0 42px' }, headerActions: { display: 'flex', alignItems: 'center', gap: 12, paddingBottom: 8 }, live: { color: '#087f62', fontSize: 12, fontWeight: 800, display: 'flex', alignItems: 'center', gap: 8 }, liveDot: { width: 8, height: 8, borderRadius: 99, background: '#45c987', boxShadow: '0 0 0 5px rgba(69,201,135,.14)' }, title: { fontSize: 'clamp(42px, 6vw, 70px)', letterSpacing: '-.075em', lineHeight: 1, maxWidth: 760, margin: '12px 0 18px', color: '#0d302e' }, emphasis: { fontStyle: 'normal', color: '#087f62' }, panel: { background: '#fff', border: '1px solid #dce8e2', borderRadius: 28, padding: 28, boxShadow: '0 20px 60px rgba(17,43,42,.06)' }, panelTop: { display: 'flex', justifyContent: 'space-between', alignItems: 'end', gap: 20, marginBottom: 24 }, panelTitle: { margin: '8px 0 0', fontSize: 32, letterSpacing: '-.06em', color: '#0d302e' }, tabBar: { display: 'flex', gap: 4, background: '#f4f8f5', borderRadius: 999, padding: 4 }, filters: { display: 'flex', gap: 10, alignItems: 'center', marginBottom: 16 }, search: { flex: 1, margin: 0 }, select: { width: 140, margin: 0, background: '#fff' }, tableWrap: { overflowX: 'auto', border: '1px solid #dce8e2', borderRadius: 18 }, table: { width: '100%', borderCollapse: 'collapse', minWidth: 760, fontSize: 13, color: '#38534e' }, badge: { display: 'inline-flex', alignItems: 'center', borderRadius: 999, padding: '6px 9px', fontSize: 11, fontWeight: 800, whiteSpace: 'nowrap' }, userCell: { display: 'flex', alignItems: 'center', gap: 11 }, avatar: { width: 36, height: 36, display: 'grid', placeItems: 'center', borderRadius: 12, background: '#d9f4e7', color: '#087f62', fontSize: 11, fontWeight: 800 }, stack: { display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: 5 }, coupon: { color: '#80600d', background: '#fff4d9', borderRadius: 7, padding: '5px 7px', fontSize: 11 }, empty: { textAlign: 'center', padding: '70px 20px', background: '#f8fbf9', borderRadius: 18 }, emptyIcon: { margin: '0 auto 14px', width: 44, height: 44, display: 'grid', placeItems: 'center', borderRadius: 15, background: '#e7f4ed', color: '#087f62', fontSize: 24 }, modelIntro: { display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 20, padding: 20, background: '#f8fbf9', borderBottom: '1px solid #dce8e2' }, registry: { display: 'flex', flexDirection: 'column', gap: 8, padding: 24, color: '#38534e' }, cardTitle: { margin: '0 0 8px', fontSize: 22, letterSpacing: '-.045em', color: '#0d302e' }, muted: { color: '#647977', lineHeight: 1.65, fontSize: 13, margin: '0 0 18px' }, bottomGrid: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginTop: 18 }, insightCard: { background: '#fff', border: '1px solid #dce8e2', borderRadius: 22, padding: 24 }, progress: { height: 8, background: '#edf3ef', borderRadius: 999, overflow: 'hidden', margin: '22px 0 8px' }, progressMeta: { display: 'flex', justifyContent: 'space-between', color: '#647977', fontSize: 11 } };
