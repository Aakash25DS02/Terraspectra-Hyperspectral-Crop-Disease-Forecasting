import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from 'recharts'

const historicalData = [
  { period: 'Week 1', risk: 32 },
  { period: 'Week 2', risk: 41 },
  { period: 'Week 3', risk: 48 },
  { period: 'Week 4', risk: 57 },
  { period: 'Week 5', risk: 52 },
  { period: 'Week 6', risk: 63 }
]

export default function HistoricalAnalysis () {
  return (
    <main className='page-content historical-analysis-page'>
      <div className='section-heading'>
        <div>
          <h2>Historical Analysis</h2>

          <p>
            Track crop disease risk changes across previous monitoring periods
          </p>
        </div>
      </div>

      <div className='model-info-banner'>
        <span>DEMO DATA – NOT ACTUAL HISTORICAL RECORDS</span>

        <p>
          The weekly disease-risk scores shown below are sample values for
          demonstration purposes. They do not represent actual historical farm
          measurements or verified ML predictions. Live historical analysis
          requires integrated farm monitoring data.
        </p>
      </div>

      <div className='analytics-card historical-chart-card'>
        <h4>Historical Risk Trends</h4>

        <p className='chart-description'>
          Average disease-risk score across previous monitoring periods
        </p>

        <div className='chart-container historical-chart-container'>
          <ResponsiveContainer width='100%' height={320}>
            <LineChart data={historicalData}>
              <CartesianGrid strokeDasharray='3 3' />

              <XAxis dataKey='period' />

              <YAxis domain={[0, 100]} tickFormatter={value => `${value}%`} />

              <Tooltip formatter={value => [`${value}%`, 'Average Risk']} />

              <Line
                type='monotone'
                dataKey='risk'
                name='Average Risk'
                stroke='#4f8f63'
                strokeWidth={3}
                dot={{ r: 5 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </main>
  )
}
