import { useEffect, useState } from 'react'
import Header from './components/Header'
import Sidebar from './components/Sidebar'
import Dashboard from './pages/Dashboard'
import RiskAnalysis from './pages/RiskAnalysis'
import HistoricalAnalysis from './pages/HistoricalAnalysis'
import AIAssistant from './pages/AIAssistant'
import SystemStatus from './pages/SystemStatus'
import ModelComparison from './pages/ModelComparison'
import PerformanceAnalytics from './pages/PerformanceAnalytics'
import OperationsCenter from './pages/OperationsCenter'
import HyperspectralUpload from './pages/HyperspectralUpload'

function App () {
  const [activePage, setActivePage] = useState('dashboard')
  const [selectedZone, setSelectedZone] = useState(null)

  const [mapRiskFilter, setMapRiskFilter] = useState('all')
  const [mapSelectedZone, setMapSelectedZone] = useState(null)

  useEffect(() => {
    if (activePage === 'dashboard' && mapSelectedZone) {
      setTimeout(() => {
        const mapSection = document.querySelector('.map-section')

        if (mapSection) {
          mapSection.scrollIntoView({
            behavior: 'smooth',
            block: 'start'
          })
        }
      }, 100)
    }
  }, [activePage, mapSelectedZone])

  const openAIForZone = zone => {
    setSelectedZone(zone)
    setActivePage('ai')
  }

  const handleRiskSelect = risk => {
    setMapRiskFilter(risk)
    setMapSelectedZone(null)
    setActivePage('dashboard')
  }

  const handleZoneSelect = zone => {
    setMapSelectedZone(zone)
    setMapRiskFilter('all')
    setActivePage('dashboard')
  }

  return (
    <div className='app'>
      <Header />

      <div className='main-layout'>
        <Sidebar activePage={activePage} setActivePage={setActivePage} />

        {activePage === 'dashboard' && (
          <Dashboard
            onAskAI={openAIForZone}
            onRiskSelect={handleRiskSelect}
            onZoneSelect={handleZoneSelect}
            mapRiskFilter={mapRiskFilter}
            mapSelectedZone={mapSelectedZone}
          />
        )}

        {activePage === 'risk' && (
          <RiskAnalysis
            onZoneSelect={handleZoneSelect}
            onAskAI={openAIForZone}
          />
        )}

        {activePage === 'history' && <HistoricalAnalysis />}

        {activePage === 'ai' && <AIAssistant selectedZone={selectedZone} />}

        {activePage === 'system' && <SystemStatus />}

        {activePage === 'models' && <ModelComparison />}

        {activePage === 'analytics' && <PerformanceAnalytics />}

        {activePage === 'upload' && <HyperspectralUpload />}

        {activePage === 'operations' && <OperationsCenter />}
      </div>
    </div>
  )
}

export default App
