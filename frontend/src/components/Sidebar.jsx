import {
  LayoutDashboard,
  Map,
  ChartLine,
  Bot,
  Settings,
  Brain,
  ChartBar,
  Tractor,
  Upload,
} from 'lucide-react'

export default function Sidebar ({ activePage, setActivePage }) {
  const navigation = [
    { id: 'dashboard', label: 'Dashboard', Icon: LayoutDashboard, color: '#60a5fa' },
    { id: 'risk', label: 'Risk Analysis', Icon: Map, color: '#38bdf8' },
    { id: 'history', label: 'Historical Analysis', Icon: ChartLine, color: '#c084fc' },
    { id: 'ai', label: 'AI Assistant', Icon: Bot, color: '#f472b6' },
    { id: 'system', label: 'System Status', Icon: Settings, color: '#c4b5fd' },
    { id: 'models', label: 'Model Comparison', Icon: Brain, color: '#f0abfc' },
    { id: 'analytics', label: 'Performance Analytics', Icon: ChartBar, color: '#4ade80' },
    { id: 'operations', label: 'Farm Operations', Icon: Tractor, color: '#2dd4bf' },
    { id: 'upload', label: 'Hyperspectral Upload', Icon: Upload, color: '#fbbf24' },
  ]

  return (
    <aside className='sidebar'>
      <nav>
        {navigation.map(({ id, label, Icon, color }) => (
          <button
            key={id}
            className={`nav-item ${activePage === id ? 'active' : ''}`}
            onClick={() => setActivePage(id)}
          >
            <span className='nav-icon' style={{ color }}>
              <Icon size={19} strokeWidth={2.2} />
            </span>
            <span>{label}</span>
          </button>
        ))}
      </nav>

      <div className='sidebar-bottom'>
        <p>TerraSpectra</p>
        <small>AI-Powered Agriculture</small>
      </div>
    </aside>
  )
}