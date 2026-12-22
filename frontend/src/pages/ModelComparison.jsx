import { useCallback, useEffect, useState } from 'react'
import { getModelStatus } from '../services/api'

function ModelCard ({ title, model, error }) {
  const available = model?.available === true

  return (
    <article className='model-comparison-card'>
      <div className='model-card-header'>
        <div>
          <span className='model-card-label'>MODEL</span>
          <h2>{title}</h2>
        </div>

        <span className={`model-status ${available ? 'available' : 'pending'}`}>
          {available ? 'Available' : 'Pending'}
        </span>
      </div>

      <div className='model-card-visual'>
        <span>{available ? '✓' : '◷'}</span>
        <p>{available ? 'Checkpoint detected' : 'Awaiting model checkpoint'}</p>
      </div>

      <div className='model-card-details'>
        <div>
          <span>Availability</span>
          <strong>{available ? 'Ready' : 'Not available'}</strong>
        </div>
        <div>
          <span>Checkpoint</span>
          <strong>{model?.filename || 'Not configured'}</strong>
        </div>
        <div>
          <span>Evaluation</span>
          <strong>Awaiting evaluation results</strong>
        </div>
      </div>

      {error && <p className='model-card-error'>{error}</p>}
    </article>
  )
}

function ModelComparison () {
  const [models, setModels] = useState({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadModels = useCallback(async () => {
    setLoading(true)
    setError('')

    try {
      const response = await getModelStatus()
      setModels(response?.models || {})
    } catch (err) {
      setError(err.message || 'Unable to fetch model status')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadModels()
  }, [loadModels])

  return (
    <main className='model-comparison-page'>
      <header className='model-comparison-header'>
        <div>
          <p className='model-eyebrow'>TERRASPECTRA • MODEL ANALYTICS</p>
          <h1>Model Comparison</h1>
          <p>
            Compare model availability and monitor evaluation readiness
            for crop disease forecasting.
          </p>
        </div>

        <button
          className='model-refresh-button'
          onClick={loadModels}
          disabled={loading}
        >
          {loading ? 'Checking...' : '↻ Refresh Models'}
        </button>
      </header>

      <section className='model-info-banner'>
        <div>
          <span>MODEL EVALUATION</span>
          <h2>Performance metrics are not available yet</h2>
          <p>
            Accuracy, precision, recall and F1-score will appear here
            when actual model evaluation results are provided by the backend.
          </p>
        </div>
      </section>

      {loading && (
        <p className='model-loading'>Loading model information...</p>
      )}

      {error && (
        <p className='model-error-message'>
          Backend response unavailable: {error}
        </p>
      )}

      <section className='model-comparison-grid'>
        <ModelCard
          title='3D-CNN'
          model={models['3d_cnn']}
          error={error}
        />

        <ModelCard
          title='Vision Transformer'
          model={models.vision_transformer}
          error={error}
        />
      </section>

      <section className='model-metrics-panel'>
        <h2>Evaluation Metrics</h2>
        <p>
          Evaluation data will be displayed after model testing is
          completed and results are connected to the frontend.
        </p>

        <div className='model-metrics-grid'>
          {['Accuracy', 'Precision', 'Recall', 'F1-Score'].map(metric => (
            <div className='model-metric-item' key={metric}>
              <span>{metric}</span>
              <strong>—</strong>
              <small>Awaiting evaluation</small>
            </div>
          ))}
        </div>
      </section>
    </main>
  )
}

export default ModelComparison