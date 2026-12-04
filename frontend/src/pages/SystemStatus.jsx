import { useCallback, useEffect, useState } from 'react'
import {
  checkBackendHealth,
  getSystemReadiness,
  getModelStatus,
  getDatasetValidation,
  getDatasetInfo
} from '../services/api'

function StatusCard ({ title, status, description, icon }) {
  const isReady =
    status === true ||
    status === 'healthy' ||
    status === 'success' ||
    status === 'available' ||
    status === 'checkpoints_available'

  return (
    <div className='system-status-card'>
      <div className='system-card-top'>
        <span className='system-card-icon'>{icon}</span>
        <span className={`system-badge ${isReady ? 'ready' : 'pending'}`}>
          {isReady ? 'Ready' : 'Pending'}
        </span>
      </div>

      <h3>{title}</h3>
      <p className='system-card-status'>
        {typeof status === 'boolean'
          ? status
            ? 'Available'
            : 'Not available'
          : status || 'Unknown'}
      </p>
      <p className='system-card-description'>{description}</p>
    </div>
  )
}

function SystemStatus () {
  const [statusData, setStatusData] = useState({})
  const [errors, setErrors] = useState({})
  const [loading, setLoading] = useState(true)
  const [lastUpdated, setLastUpdated] = useState(null)

  const refreshStatus = useCallback(async () => {
    setLoading(true)

    const requests = {
      backend: checkBackendHealth,
      readiness: getSystemReadiness,
      models: getModelStatus,
      validation: getDatasetValidation,
      dataset: getDatasetInfo
    }

    const results = await Promise.allSettled(
      Object.entries(requests).map(async ([key, request]) => [
        key,
        await request()
      ])
    )

    const newData = {}
    const newErrors = {}

    results.forEach((result, index) => {
      const key = Object.keys(requests)[index]

      if (result.status === 'fulfilled') {
        newData[key] = result.value[1]
      } else {
        newErrors[key] = result.reason?.message || 'Unable to load data'
      }
    })

    setStatusData(newData)
    setErrors(newErrors)
    setLastUpdated(new Date().toLocaleString())
    setLoading(false)
  }, [])

  useEffect(() => {
    refreshStatus()
  }, [refreshStatus])

  const readiness = statusData.readiness || {}
  const models = statusData.models?.models || {}
  const dataset = statusData.dataset?.dataset || {}
  const validation = statusData.validation || {}

  const modelEntries = [
    ['3D-CNN', models['3d_cnn']],
    ['Vision Transformer', models.vision_transformer]
  ]

  const readyCount = [
    readiness.api_ready,
    readiness.dataset_ready,
    readiness.model_checkpoints_available,
    readiness.ml_inference_configured
  ].filter(Boolean).length

  return (
    <main className='system-status-page'>
      <div className='system-status-header'>
        <div>
          <p className='system-eyebrow'>TERRASPECTRA MONITORING</p>
          <h1>System Status</h1>
          <p>
            Monitor backend connectivity, dataset validation and machine
            learning model readiness.
          </p>
        </div>

        <button
          className='system-refresh-button'
          onClick={refreshStatus}
          disabled={loading}
        >
          {loading ? 'Checking...' : '↻ Refresh Status'}
        </button>
      </div>

      <section className='system-readiness-panel'>
        <div>
          <h2>Overall System Readiness</h2>
          <p>
            {readiness.message || 'Waiting for backend readiness information.'}
          </p>
        </div>

        <div className='system-readiness-score'>
          <strong>{readyCount}/4</strong>
          <span>Readiness checks passed</span>
        </div>
      </section>

      {loading && (
        <p className='system-loading'>Checking system components...</p>
      )}

      <section className='system-status-grid'>
        <StatusCard
          title='Backend API'
          status={statusData.backend?.status || false}
          description={
            statusData.backend?.service ||
            errors.backend ||
            'Backend connection status'
          }
          icon='🖥️'
        />

        <StatusCard
          title='Dataset'
          status={readiness.dataset_ready}
          description={
            validation.errors?.join(' ') ||
            errors.validation ||
            validation.message ||
            errors.dataset ||
            'Hyperspectral dataset validation'
          }
          icon='🗄️'
        />

        {modelEntries.map(([name, model]) => (
          <StatusCard
            key={name}
            title={name}
            status={model?.available || false}
            description={
              model?.filename ||
              errors.models ||
              'Model checkpoint not available'
            }
            icon='🧠'
          />
        ))}

        <StatusCard
          title='ML Inference'
          status={readiness.ml_inference_configured}
          description='Model loading and prediction configuration'
          icon='🔬'
        />
      </section>

      <section className='system-detail-grid'>
        <div className='system-detail-panel'>
          <h2>Dataset Information</h2>

          {dataset.total_samples !== undefined ? (
            <div className='system-metrics'>
              <div>
                <strong>{dataset.total_samples}</strong>
                <span>Total Samples</span>
              </div>
              <div>
                <strong>{dataset.spectral_bands ?? '—'}</strong>
                <span>Spectral Bands</span>
              </div>
              <div>
                <strong>{dataset.classes?.length ?? '—'}</strong>
                <span>Classes</span>
              </div>
            </div>
          ) : (
            <p className='system-muted'>
              {errors.dataset || 'Dataset information is unavailable.'}
            </p>
          )}
        </div>

        <div className='system-detail-panel'>
          <h2>Dataset Validation</h2>

          <p>
            Validation status:{' '}
            <strong>{validation.status || 'Not available'}</strong>
          </p>

          <p>
            Valid dataset:{' '}
            <strong>
              {validation.valid === undefined
                ? 'Unknown'
                : validation.valid
                ? 'Yes'
                : 'No'}
            </strong>
          </p>

          {validation.errors?.length > 0 && (
            <ul className='system-error-list'>
              {validation.errors.map((error, index) => (
                <li key={index}>{String(error)}</li>
              ))}
            </ul>
          )}

          {errors.validation && (
            <p className='system-muted'>{errors.validation}</p>
          )}
        </div>
      </section>

      <div className='system-footer'>
        <span>Last checked: {lastUpdated || 'Not checked yet'}</span>
        <span>
          {readiness.ml_inference_configured
            ? 'Inference configured'
            : 'ML integration pending'}
        </span>
      </div>
    </main>
  )
}

export default SystemStatus
