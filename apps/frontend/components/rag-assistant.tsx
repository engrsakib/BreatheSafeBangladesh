'use client';

import { useState } from 'react';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4010';

export default function RagAssistant() {
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [citations, setCitations] = useState<Array<{ content: string }>>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  async function ask() {
    if (question.trim().length < 3) return;
    setLoading(true); setError('');
    try {
      const response = await fetch(`${API}/api/v1/rag/query`, { method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question }) });
      const payload = await response.json();
      if (!response.ok) {
        const reason = payload.detail?.reason;
        throw new Error(reason === 'ollama_unavailable' ? 'No reliable source found right now. The knowledge service is temporarily offline.' : 'No reliable source found right now.');
      }
      setAnswer(payload.answer || 'No reliable source found.'); setCitations(payload.citations || []);
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'No reliable source found right now.'); }
    finally { setLoading(false); }
  }
  return <section className="forecast-section rag-assistant"><div className="section-heading-inline"><div><span className="eyebrow">Knowledge assistant</span><h2>Understand the signal</h2><p>Ask about AQI, PM2.5 or local safety guidance. Answers are grounded in indexed sources.</p></div></div><div className="rag-form"><input className="input" value={question} onChange={(event) => setQuestion(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter') ask(); }} placeholder="Why does PM2.5 matter?" aria-label="Ask the knowledge assistant" /><button className="btn btn-primary" onClick={ask} disabled={loading}>{loading ? 'Checking...' : 'Ask'}</button></div>{error && <p className="dashboard-alert" role="alert">{error}</p>}{answer && <div className="rag-answer"><strong>{answer}</strong>{citations.length > 0 && <div className="rag-citations"><span>Sources</span>{citations.map((citation, index) => <small key={index}>{citation.content.slice(0, 180)}{citation.content.length > 180 ? '…' : ''}</small>)}</div>}</div>}</section>;
}
