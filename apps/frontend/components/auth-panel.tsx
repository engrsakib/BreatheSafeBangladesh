'use client';

import Link from 'next/link';
import { useState } from 'react';

const CODE_LENGTH = 16;
const makeCode = () => Array.from({ length: CODE_LENGTH }, () => Math.floor(Math.random() * 10)).join('');

export function AuthPanel() {
  const [codeMode, setCodeMode] = useState(false);
  const [code, setCode] = useState('');
  const [guestCode, setGuestCode] = useState('');
  const [error, setError] = useState('');

  const createGuest = () => {
    const generated = makeCode();
    localStorage.setItem('breathesafe_guest_code', generated);
    setCode(generated);
    setGuestCode(generated);
    setError('');
  };

  const continueWithCode = () => {
    const clean = code.replace(/\D/g, '').slice(0, CODE_LENGTH);
    setCode(clean);
    if (clean.length !== CODE_LENGTH) {
      setError('Enter all 16 digits to continue.');
      return;
    }
    localStorage.setItem('breathesafe_guest_code', clean);
    setGuestCode(clean);
    setError('');
  };

  return (
    <div className="auth-wrap">
      <div className="auth-card">
        <Link href="/" className="brand"><span className="brand-mark">◌</span><span>BreatheSafe</span></Link>
        <h1>{codeMode ? 'Use your 16-digit code' : 'Welcome back'}</h1>
        <p>{codeMode ? 'Paste your numeric access code. No password is needed.' : 'Sign in to save locations, alerts and your daily air plan.'}</p>
        {codeMode ? (
          <>
            {guestCode ? (
              <><div className="coupon">Guest workspace active · {guestCode}</div><p>Your passwordless workspace is ready on this device. Create a full account later to sync it everywhere.</p></>
            ) : (
              <>
                <label className="code-label">16-digit access code
                  <input className="input code-input" inputMode="numeric" pattern="[0-9]*" maxLength={CODE_LENGTH} autoComplete="one-time-code" placeholder="0000 0000 0000 0000" value={code} onChange={(event) => { setCode(event.target.value.replace(/\D/g, '').slice(0, CODE_LENGTH)); setError(''); }} onPaste={(event) => { event.preventDefault(); setCode(event.clipboardData.getData('text').replace(/\D/g, '').slice(0, CODE_LENGTH)); }} />
                </label>
                <span className="code-helper">Paste or type 16 numbers · password not required</span>
                {error && <span className="code-error">{error}</span>}
                <button className="btn btn-primary" style={{ width: '100%', marginTop: 18 }} onClick={continueWithCode}>Continue with code</button>
                <button className="btn btn-secondary" style={{ width: '100%', marginTop: 10 }} onClick={createGuest}>Create a new guest code</button>
              </>
            )}
            <button className="btn btn-quiet" onClick={() => { setCodeMode(false); setGuestCode(''); setError(''); }}>Back to sign in</button>
          </>
        ) : (
          <>
            <label>Email<input className="input" type="email" placeholder="you@example.com" /></label>
            <label>Password<input className="input" type="password" placeholder="••••••••" /></label>
            <button className="btn btn-primary" style={{ width: '100%' }}>Sign in</button>
            <div className="auth-divider">or</div>
            <button className="btn btn-secondary" style={{ width: '100%' }} onClick={() => setCodeMode(true)}>Sign in with code</button>
          </>
        )}
        <p style={{ marginTop: 24, fontSize: 12 }}>By continuing, you agree to our community safety and data-use principles.</p>
      </div>
    </div>
  );
}
