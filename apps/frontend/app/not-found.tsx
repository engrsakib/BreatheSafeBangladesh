import Link from 'next/link';
import './not-found.css';
export default function NotFound() { return <main className="not-found-screen"><div className="not-found-mark">404</div><span className="eyebrow">Lost in the air</span><h1>This page drifted away.</h1><p>The address may be outdated, or the page may have moved. Let’s get you back to a clear view.</p><div className="not-found-actions"><Link href="/" className="btn btn-primary">Back home</Link><Link href="/dashboard" className="btn btn-secondary">Open dashboard</Link></div></main>; }
