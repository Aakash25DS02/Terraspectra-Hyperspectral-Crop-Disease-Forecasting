import { farmZones } from '../data/farmData'
import ZoneRiskChart from '../components/ZoneRiskChart'

export default function RiskAnalysis ({
  onZoneSelect,
  onAskAI
}) {
  const totalZones = farmZones.length

  const healthyZones = farmZones.filter(
    zone => zone.risk === 'healthy'
  ).length

  const moderateZones = farmZones.filter(
    zone => zone.risk === 'moderate'
  ).length

  const highZones = farmZones.filter(
    zone => zone.risk === 'high'
  ).length

  const highestRiskZone = farmZones.reduce(
    (highest, zone) =>
      zone.score > highest.score ? zone : highest,
    farmZones[0]
  )

  return (
    <main className='page-content risk-analysis-page'>

      <div className='section-heading'>
        <div>
          <h2>Risk Analysis</h2>
          <p>
            Detailed analysis of crop disease risk across monitored farm zones
          </p>
        </div>
      </div>

      <div className='risk-summary-grid'>

        <div className='analytics-card'>
          <span className='summary-label'>Total Zones</span>
          <strong>{totalZones}</strong>
          <p>Monitored farm zones</p>
        </div>

        <div className='analytics-card'>
          <span className='summary-label'>Healthy</span>
          <strong>{healthyZones}</strong>
          <p>Low-risk zones</p>
        </div>

        <div className='analytics-card'>
          <span className='summary-label'>Moderate</span>
          <strong>{moderateZones}</strong>
          <p>Require monitoring</p>
        </div>

        <div className='analytics-card'>
          <span className='summary-label'>High Risk</span>
          <strong>{highZones}</strong>
          <p>Require attention</p>
        </div>

      </div>

      <ZoneRiskChart />

      <div className='analytics-card zone-details-card'>

        <h4>Zone Risk Details</h4>

        <div className='risk-zone-list'>

          {farmZones.map(zone => (
            <div
              className='risk-zone-row'
              key={zone.zone}
            >

              <div>
                <strong>{zone.zone}</strong>

                <span>
                  {zone.status}
                </span>
              </div>

              <div>
                <strong>{zone.score}%</strong>

                <span>
                  {zone.disease} disease risk
                </span>
              </div>

              <button
                className='zone-action-button'
                onClick={() => onZoneSelect(zone.zone)}
              >
                View Zone
              </button>

            </div>
          ))}

        </div>

      </div>

      <div className='monitoring-summary'>

        <div className='monitoring-icon'>
          🧠
        </div>

        <div>

          <span>
            RISK ASSESSMENT
          </span>

          <h4>
            {highestRiskZone.zone} has the highest
            disease-risk score at {highestRiskZone.score}%.
          </h4>

          <p>
            This zone currently requires the highest
            level of monitoring and attention.
          </p>

          <button
            className='zone-action-button'
            onClick={() => onAskAI(highestRiskZone)}
          >
            🤖 Ask AI About This Zone
          </button>

        </div>

      </div>

    </main>
  )
}