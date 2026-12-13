'use client';

type HistoryPoint = { recorded_at: string; aqi: number; pm25: number | null };
type Props = { points: HistoryPoint[]; currentAqi?: number; currentPm25?: number; loading: boolean; error: string };

function pathFor(points: HistoryPoint[], key: 'aqi' | 'pm25') {
  const usable = points.filter((point) => point[key] != null);
  if (usable.length < 2) return '';
  const values = usable.map((point) => point[key] as number);
  const min = Math.min(...values); const range = Math.max(...values) - min || 1;
  return usable.map((point, index) => { const x = (index / (usable.length - 1)) * 720; const y = 180 - (((point[key] as number) - min) / range) * 180; return `${index ? 'L' : 'M'}${x.toFixed(1)},${y.toFixed(1)}`; }).join(' ');
}

export default function HistoricalAirChart({ points, currentAqi, currentPm25, loading, error }: Props) {
  const average = (key: 'aqi' | 'pm25') => { const values = points.map((point) => point[key]).filter((value): value is number => value != null); return values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : null; };
  const averageAqi = average('aqi'); const averagePm25 = average('pm25');
  return <section className="history-section"><div className="section-heading-inline history-heading"><div><span className="eyebrow">Last 24 hours</span><h2>Current against the day</h2><p>See how the latest reading compares with the recent local pattern.</p></div>{points.length > 1 && <span className="history-count">{points.length} readings</span>}</div>{loading ? <div className="history-empty">Loading recent air-quality readings...</div> : error ? <div className="history-empty" role="status">{error}</div> : points.length > 1 ? <><div className="history-chart-wrap"><svg className="history-chart" viewBox="0 0 720 180" role="img" aria-label="Air-quality history chart"><path className="history-grid-line" d="M0 0H720 M0 90H720 M0 180H720" /><path className="history-line history-line-aqi" d={pathFor(points, 'aqi')} /><path className="history-line history-line-pm25" d={pathFor(points, 'pm25')} /></svg><div className="history-legend"><span><i className="legend-dot aqi-dot" />AQI</span><span><i className="legend-dot pm25-dot" />PM2.5</span><small>{new Date(points[points.length - 1].recorded_at).toLocaleString('en-BD', { dateStyle: 'medium', hour: 'numeric' })} · latest available</small></div></div><div className="history-comparison"><div><span>Current AQI</span><strong>{currentAqi == null ? '—' : Math.round(currentAqi)}</strong><small>{averageAqi == null ? 'No baseline' : `${currentAqi >= averageAqi ? 'above' : 'below'} 24h average of ${Math.round(averageAqi)}`}</small></div><div><span>Current PM2.5</span><strong>{currentPm25 == null ? '—' : currentPm25.toFixed(1)}</strong><small>{averagePm25 == null ? 'No baseline' : `${currentPm25 >= averagePm25 ? 'above' : 'below'} 24h average of ${averagePm25.toFixed(1)} µg/m³`}</small></div></div></> : <div className="history-empty">Historical readings are not available for this location yet.</div>}</section>;
}
