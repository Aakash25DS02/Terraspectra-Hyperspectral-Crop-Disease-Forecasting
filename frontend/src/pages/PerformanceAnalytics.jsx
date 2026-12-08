import { useCallback, useEffect, useState } from 'react'
import {
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from 'recharts'
import {
  getDatasetStatistics,
  getDatasetClassAnalysis,
  getDatasetQualityReport,
  getModelStatus,
  getSystemReadiness
} from '../services/api'

export default function PerformanceAnalytics () {
  const [statistics, setStatistics] = useState(null)
  const [classAnalysis, setClassAnalysis] = useState(null)
  const [quality, setQuality] = useState(null)
  const [modelStatus, setModelStatus] = useState(null)
  const [readiness, setReadiness] = useState(null)
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState('')

  const loadAnalytics = useCallback(async (isRefresh = false) => {
    if (isRefresh) {
      setRefreshing(true)
    } else {
      setLoading(true)
    }

    setError('')

    try {
      const results = await Promise.allSettled([
        getDatasetStatistics(),
        getDatasetClassAnalysis(),
        getDatasetQualityReport(),
        getModelStatus(),
        getSystemReadiness()
      ])

      setStatistics(results[0].status === 'fulfilled' ? results[0].value : null)
      setClassAnalysis(
        results[1].status === 'fulfilled' ? results[1].value : null
      )
      setQuality(results[2].status === 'fulfilled' ? results[2].value : null)
      setModelStatus(
        results[3].status === 'fulfilled' ? results[3].value : null
      )
      setReadiness(results[4].status === 'fulfilled' ? results[4].value : null)

      if (results.every(result => result.status === 'rejected')) {
        setError('Unable to load analytics. Check the backend connection.')
      }
    } catch {
      setError('Unable to load analytics. Check the backend connection.')
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [])

  useEffect(() => {
    loadAnalytics()
  }, [loadAnalytics])

  const qualityChartData = quality
    ? [
        { name: 'Passed', checks: quality.passed_checks },
        { name: 'Failed', checks: quality.failed_checks }
      ]
    : []

  const evaluationMetrics = ['Accuracy', 'Precision', 'Recall', 'F1-Score']

  if (loading) {
    return (
      <div className='performance-page'>
        <h2>Performance Analytics</h2>
        <p>Loading analytics...</p>
      </div>
    )
  }

  return (
    <div className='performance-page'>
      <div className='performance-header'>
        <div>
          <h2>Performance Analytics</h2>
          <p>Dataset insights and model evaluation readiness</p>
        </div>

        <button onClick={() => loadAnalytics(true)} disabled={refreshing}>
          {refreshing ? 'Refreshing...' : '↻ Refresh'}
        </button>
      </div>

      {error && <p className='analytics-error'>{error}</p>}

      <section className='analytics-section'>
        <h3>Dataset Overview</h3>

        <div className='performance-grid'>
          <article className='performance-card'>
            <span>Total Samples</span>
            <strong>{statistics?.total_samples ?? 'Pending'}</strong>
          </article>

          <article className='performance-card'>
            <span>Spectral Bands</span>
            <strong>{statistics?.spectral_bands ?? 'Pending'}</strong>
          </article>

          <article className='performance-card'>
            <span>Number of Classes</span>
            <strong>{statistics?.number_of_classes ?? 'Pending'}</strong>
          </article>

          <article className='performance-card'>
            <span>Dataset Quality Checks</span>
            <strong>
              {quality
                ? `${quality.passed_checks}/${quality.total_checks}`
                : 'Pending'}
            </strong>
          </article>
        </div>
      </section>

      <section className='analytics-section'>
        <h3>Spectral Band Analysis</h3>

        {Number.isFinite(statistics?.spectral_bands) &&
        statistics.spectral_bands > 0 ? (
          <div className='performance-grid'>
            <article className='performance-card'>
              <span>Total Spectral Bands</span>
              <strong>{statistics.spectral_bands}</strong>
              <small>Detected in the dataset</small>
            </article>
          </div>
        ) : (
          <div className='analytics-card'>
            <p className='analytics-note'>
              Spectral band information is pending. It will be displayed after
              the hyperspectral dataset is connected successfully.
            </p>
          </div>
        )}
      </section>

      <section className='analytics-section'>
        <h3>Model Evaluation Metrics</h3>
        <p className='analytics-note'>
          Model checkpoints and inference are not configured yet. Metrics will
          appear after model evaluation.
        </p>

        <div className='performance-grid'>
          {evaluationMetrics.map(metric => (
            <article className='performance-card' key={metric}>
              <span>{metric}</span>
              <strong>—</strong>
              <small>Awaiting evaluation</small>
            </article>
          ))}
        </div>
      </section>

      <section className='analytics-section'>
        <h3>Model Availability</h3>

        <div className='performance-grid'>
          {['3d_cnn', 'vision_transformer'].map(modelKey => {
            const model = modelStatus?.models?.[modelKey]

            return (
              <article className='performance-card' key={modelKey}>
                <span>
                  {modelKey === '3d_cnn' ? '3D-CNN' : 'Vision Transformer'}
                </span>
                <strong>{model?.available ? 'Available' : 'Pending'}</strong>
                <small>
                  {model?.filename ?? 'Checkpoint information unavailable'}
                </small>
              </article>
            )
          })}
        </div>
      </section>

      <section className='analytics-section'>
        <h3>Dataset Quality Visualization</h3>

        {qualityChartData.length > 0 ? (
          <div className='analytics-card'>
            <p className='chart-description'>
              Actual dataset validation results
            </p>

            <div className='chart-container'>
              <ResponsiveContainer width='100%' height={280}>
                <BarChart data={qualityChartData}>
                  <CartesianGrid strokeDasharray='3 3' />
                  <XAxis dataKey='name' />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar
                    dataKey='checks'
                    name='Validation Checks'
                    radius={[6, 6, 0, 0]}
                  >
                    {qualityChartData.map((entry, index) => (
                      <Cell
                        key={`quality-${index}`}
                        fill={entry.name === 'Passed' ? '#4f8f63' : '#dc4a4a'}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            <p className='analytics-note'>
              {quality.failed_checks} validation check(s) failed.
            </p>

            {quality.errors?.map((message, index) => (
              <p className='analytics-error' key={index}>
                {message}
              </p>
            ))}
          </div>
        ) : (
          <p className='analytics-note'>
            Dataset quality information is unavailable.
          </p>
        )}
      </section>

      <section className='analytics-section'>
        <h3>Dataset Class Distribution</h3>

        {classAnalysis?.class_distribution &&
        Object.keys(classAnalysis.class_distribution).length > 0 ? (
          <div className='analytics-card'>
            <p className='chart-description'>
              Number of samples in each disease category
            </p>

            <div className='chart-container'>
              <ResponsiveContainer width='100%' height={320}>
                <BarChart
                  data={Object.entries(classAnalysis.class_distribution).map(
                    ([className, count]) => ({
                      className: className.replaceAll('_', ' '),
                      samples: count
                    })
                  )}
                  layout='vertical'
                  margin={{ left: 20, right: 20 }}
                >
                  <CartesianGrid strokeDasharray='3 3' />
                  <XAxis type='number' allowDecimals={false} />
                  <YAxis type='category' dataKey='className' width={140} />
                  <Tooltip />
                  <Bar
                    dataKey='samples'
                    name='Samples'
                    fill='#4f8f63'
                    radius={[0, 6, 6, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        ) : (
          <p className='analytics-note'>
            Class distribution visualization is pending until the hyperspectral
            dataset becomes available.
          </p>
        )}
      </section>

      <section className='analytics-section'>
        <h3>System Readiness</h3>

        <div className='readiness-list'>
          {[
            ['API', readiness?.api_ready],
            ['Dataset', readiness?.dataset_ready],
            ['Model Checkpoints', readiness?.model_checkpoints_available],
            ['ML Inference', readiness?.ml_inference_configured]
          ].map(([name, ready]) => (
            <div className='readiness-item' key={name}>
              <span>{name}</span>
              <strong>
                {ready === true
                  ? 'Ready'
                  : ready === false
                  ? 'Pending'
                  : 'Unavailable'}
              </strong>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
