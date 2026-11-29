import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from 'recharts'
import { farmZones } from '../data/farmData'

export default function ZoneRiskChart () {
  const chartData = farmZones.map(zone => ({
    zone: zone.zone,
    riskScore: zone.score
  }))

  return (
    <div className='analytics-card zone-risk-chart'>
      <h4>Zone Risk Scores</h4>
      <p className='chart-description'>
        Disease-risk score across monitored farm zones
      </p>

      <div className='chart-container'>
        <ResponsiveContainer width='100%' height={280}>
          <BarChart data={chartData}>
            <CartesianGrid strokeDasharray='3 3' />
            <XAxis dataKey='zone' />
            <YAxis
              domain={[0, 100]}
              tickFormatter={value => `${value}%`}
            />
            <Tooltip
              formatter={value => [`${value}%`, 'Risk Score']}
            />
            <Bar
              dataKey='riskScore'
              name='Risk Score'
              fill='#4f8f63'
              radius={[6, 6, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}