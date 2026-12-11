import './globals.css';
import type { Metadata } from 'next';

export const metadata: Metadata = { title: 'BreatheSafe Bangladesh — Know the air. Protect the day.', description: 'Clear, local air-quality intelligence for healthier decisions across Bangladesh.' };
export default function Layout({children}:{children:React.ReactNode}) { return <html lang="en"><body>{children}</body></html> }
