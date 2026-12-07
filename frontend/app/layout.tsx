import './styles.css';
import './verification.css';
export const metadata = { title: 'Founderly — thoughtful outreach', description: 'Find your people and write with intention.' };
export default function Layout({children}: {children: React.ReactNode}) { return <html lang="en"><body>{children}</body></html>; }
