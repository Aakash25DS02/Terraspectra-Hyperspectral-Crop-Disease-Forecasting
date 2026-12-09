export default function Sidebar ({ activePage, setActivePage }) {
  return (
    <aside className='sidebar'>
      <nav>
        <button
          className={`nav-item ${activePage === 'dashboard' ? 'active' : ''}`}
          onClick={() => setActivePage('dashboard')}
        >
          <span>📊</span>
          <span>Dashboard</span>
        </button>

        <button
          className={`nav-item ${activePage === 'operations' ? 'active' : ''}`}
          onClick={() => setActivePage('operations')}
        >
          <span>⚙️</span>
          <span>Farm Operations</span>
        </button>

        <button
          className={`nav-item ${activePage === 'risk' ? 'active' : ''}`}
          onClick={() => setActivePage('risk')}
        >
          <span>🗺️</span>
          <span>Risk Analysis</span>
        </button>

        <button
          className={`nav-item ${activePage === 'history' ? 'active' : ''}`}
          onClick={() => setActivePage('history')}
        >
          <span>📈</span>
          <span>Historical Analysis</span>
        </button>

        <button
          className={`nav-item ${activePage === 'ai' ? 'active' : ''}`}
          onClick={() => setActivePage('ai')}
        >
          <span>🤖</span>
          <span>AI Assistant</span>
        </button>

        <button
          className={`nav-item ${activePage === 'system' ? 'active' : ''}`}
          onClick={() => setActivePage('system')}
        >
          <span>⚙️</span>
          <span>System Status</span>
        </button>

        <button
          className={`nav-item ${activePage === 'models' ? 'active' : ''}`}
          onClick={() => setActivePage('models')}
        >
          <span>🧠</span>
          <span>Model Comparison</span>
        </button>

        <button
          className={`nav-item ${activePage === 'analytics' ? 'active' : ''}`}
          onClick={() => setActivePage('analytics')}
        >
          <span>📊</span>
          <span>Performance Analytics</span>
        </button>
      </nav>

      <div className='sidebar-bottom'>
        <p>TerraSpectra</p>
        <small>AI-Powered Agriculture</small>
      </div>
    </aside>
  )
}
