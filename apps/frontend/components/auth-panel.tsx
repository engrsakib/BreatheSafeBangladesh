'use client';

import Link from 'next/link';
import { useState } from 'react';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4010';
const cleanCode = (value: string) => value.replace(/\D/g, '').slice(0, 16);

export function AuthPanel() {
  const [codeMode, setCodeMode] = useState(false);
  const [code, setCode] = useState('');
  const [createdCode, setCreatedCode] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function createGuest() {
    setBusy(true); setError('');
    try {
      const response = await fetch(`${API}/api/v1/auth/guest`, { method: 'POST', credentials: 'include' });
      if (!response.ok) throw new Error('Could not create a guest workspace.');
      const data = await response.json();
      setCreatedCode(data.guest_code);
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Network error.'); }
    finally { setBusy(false); }
  }

  async function continueWithCode() {
    const normalized = cleanCode(code);
    setCode(normalized); setError('');
    if (normalized.length !== 16) { setError('Enter all 16 digits to continue.'); return; }
    setBusy(true);
    try {
      const response = await fetch(`${API}/api/v1/auth/guest/login`, { method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ guest_code: normalized }) });
      if (!response.ok) throw new Error(response.status === 429 ? 'Too many attempts. Try again later.' : 'Invalid guest code.');
      window.location.href = '/dashboard';
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Network error.'); }
    finally { setBusy(false); }
  }

  return <div className="auth-wrap"><div className="auth-card">
    <Link href="/" className="brand"><span className="brand-mark">◌</span><span>BreatheSafe</span></Link>
    <h1>{codeMode ? 'Use your 16-digit code' : 'Welcome back'}</h1>
    <p>{codeMode ? 'Your code opens your passwordless guest workspace.' : 'Sign in to save locations, alerts and your daily air plan.'}</p>
    {codeMode ? <>
      {createdCode ? <><div className="coupon">Your guest code: {createdCode.slice(0, 4)} {createdCode.slice(4, 8)} {createdCode.slice(8, 12)} {createdCode.slice(12)}</div><p>Save this code. It is shown only during workspace creation.</p><button className="btn btn-primary" style={{ width: '100%' }} onClick={() => { window.location.href = '/dashboard'; }}>Continue to workspace</button></> : <>
        <label className="code-label">16-digit access code<input className="input code-input" inputMode="numeric" pattern="[0-9]*" maxLength={16} autoComplete="one-time-code" placeholder="0000 0000 0000 0000" value={code} onChange={(event) => { setCode(cleanCode(event.target.value)); setError(''); }} onPaste={(event) => { event.preventDefault(); setCode(cleanCode(event.clipboardData.getData('text'))); }} /></label>
        <span className="code-helper">Paste or type 16 numbers · password not required</span>{error && <span className="code-error">{error}</span>}
        <button className="btn btn-primary" style={{ width: '100%', marginTop: 18 }} onClick={continueWithCode} disabled={busy}>{busy ? 'Connecting…' : 'Continue with code'}</button>
        <button className="btn btn-secondary" style={{ width: '100%', marginTop: 10 }} onClick={createGuest} disabled={busy}>Create a new guest code</button>
      </>}
      <button className="btn btn-quiet" onClick={() => { setCodeMode(false); setCreatedCode(''); setError(''); }}>Back to sign in</button>
    </> : <><label>Email<input className="input" type="email" placeholder="you@example.com" /></label><label>Password<input className="input" type="password" placeholder="••••••••" /></label><button className="btn btn-primary" style={{ width: '100%' }} disabled>Registered login coming soon</button><div className="auth-divider">or</div><button className="btn btn-secondary" style={{ width: '100%' }} onClick={() => setCodeMode(true)}>Sign in with code</button></>}
    <p style={{ marginTop: 24, fontSize: 12 }}>By continuing, you agree to our community safety and data-use principles.</p>
  </div></div>;
}
