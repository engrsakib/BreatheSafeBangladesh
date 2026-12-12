import './page-loader.css';

export default function PageLoader({ label = 'Restoring your workspace' }: { label?: string }) {
  return <main className="loader-screen"><div className="loader-orbit"><span className="loader-core">◌</span></div><div className="loader-brand">BreatheSafe</div><p>{label}<span className="loader-dots">...</span></p><div className="loader-bar"><span /></div></main>;
}
