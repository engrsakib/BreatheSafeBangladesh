import DashboardClient from '../../components/dashboard-client';
import { Header } from '../../components/site-shell';

export default function Dashboard() {
  return <><Header/><div id="main-content"><DashboardClient /></div></>;
}
