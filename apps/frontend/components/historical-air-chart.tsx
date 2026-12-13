'use client';

type HistoryPoint = { recorded_at: string; aqi: number; pm25: number | null };
type Props = { points: HistoryPoint[]; currentAqi?: number; currentPm25?: number; loading: boolean; error: string };

function pathFor(points: HistoryPoint[], key: 'aqi' | 'pm25') {
  const values = points.map((point) => point[key]).filter((value): value is number => typeof value === 'number' && Number.isFinite(value));
  if (values.length < 2) return '';
  const min = Math.min(...values); const range = Math.max(...values) - min || 1;
  return points.map((point, index) => { const value = point[key]; if (value == null || !Number.isFinite(value)) return ''; const x = (index / (points.length - 1)) * 720; const y = 180 - ((value - min) / range) * 180; return `${index ? 'L' : 'M'}${x.toFixed(1)},${y.toFixed(1)}`; }).filter(Boolean).join(' ');
}

export default function HistoricalAirChart({ points, currentAqi, currentPm25, loading, error }: Props) {
  const ordered = [...points].filter((point) => Number.isFinite(point.aqi) && Number.isFinite(new Date(point.recorded_at).getTime())).sort((a, b) => new Date(a.recorded_at).getTime() - new Date(b.recorded_at).getTime());
  const average = (key: 'aqi' | 'pm25') => { const values = ordered.map((point) => point[key]).filter((value): value is number => typeof value === 'number' && Number.isFinite(value)); return values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : null; };
  const averageAqi = average('aqi'); const averagePm25 = average('pm25');
  return <section className="history-section"><div className="section-heading-inline history-heading"><div><span className="eyebrow">Recent history</span><h2>Current against the day</h2><p>Historical readings are shown in chronological order for the selected location.</p></div>{ordered.length > 0 && <span className="history-count">{ordered.length} readings</span>}</div>{loading ? <div className="history-empty">Loading recent air-quality readings…</div> : error ? <div className="history-empty">{error}</div> : ordered.length > 1 ? <><div className="history-chart-wrap"><svg className="history-chart" viewBox="0 0 720 180" role="img" aria-label="Air-quality history chart"><path className="history-grid-line" d="M0 0H720 M0 90H720 M0 180H720" /><path className="history-line history-line-aqi" d={pathFor(ordered, 'aqi')} /><path className="history-line history-line-pm25" d={pathFor(ordered, 'pm25')} /></svg><div className="history-legend"><span><i className="legend-dot aqi-dot" />AQI</span><span><i className="legend-dot pm25-dot" />PM2.5</span><small>{new Date(ordered[ordered.length - 1].recorded_at).toLocaleString('en-BD', { dateStyle: 'medium', hour: 'numeric' })} · latest available</small></div></div><div className="history-comparison"><div><span>Current AQI</span><strong>{currentAqi == null ? '—' : Math.round(currentAqi)}</strong><small>{averageAqi == null ? 'No baseline' : `${currentAqi >= averageAqi ? 'above' : 'below'} recent average of ${Math.round(averageAqi)}`}</small></div><div><span>Current PM2.5</span><strong>{currentPm25 == null ? '—' : currentPm25.toFixed(1)}</strong><small>{averagePm25 == null ? 'No baseline' : `${currentPm25 >= averagePm25 ? 'above' : 'below'} recent average of ${averagePm25.toFixed(1)} µg/m³`}</small></div></div></> : <div className="history-empty">Historical readings are not available for this location yet.</div>}</section>;
}
