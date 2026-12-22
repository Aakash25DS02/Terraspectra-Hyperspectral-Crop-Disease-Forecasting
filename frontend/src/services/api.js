const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export async function checkBackendHealth () {
  const response = await fetch(`${API_BASE_URL}/health`)

  if (!response.ok) {
    throw new Error('Backend health check failed')
  }

  return response.json()
}

export async function getFarmSummary () {
  const response = await fetch(`${API_BASE_URL}/api/v1/dashboard/summary`)

  if (!response.ok) {
    throw new Error('Failed to fetch farm summary')
  }

  return response.json()
}

export async function getFarmPreview () {
  const response = await fetch(`${API_BASE_URL}/api/v1/dataset/info`)

  if (!response.ok) {
    throw new Error('Failed to fetch farm data')
  }

  return response.json()
}


export async function askAI (question, zone = null, zones = []) {
  const zoneContext = zone
    ? {
        zone: zone.zone,
        score: zone.score,
        risk: zone.risk,
        disease: zone.disease,
        status: zone.status,
        crop: zone.crop,
        confidence: zone.confidence,
        area: zone.area,
        timestamp: zone.timestamp
      }
    : null

  const response = await fetch(`${API_BASE_URL}/ai/ask`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      question,
      zone: zoneContext,
      zones
    })
  })

  if (!response.ok) {
    throw new Error('AI request failed')
  }

  return response.json()
}


async function fetchApiData (endpoint) {
  const response = await fetch(`${API_BASE_URL}${endpoint}`)

  if (!response.ok) {
    throw new Error(`Request failed (${response.status})`)
  }

  return response.json()
}

export async function getSystemReadiness () {
  return fetchApiData('/api/v1/system/readiness')
}

export async function getModelStatus () {
  return fetchApiData('/api/v1/model/status')
}

export async function getDatasetValidation () {
  return fetchApiData('/api/v1/dataset/validate')
}

export async function getDatasetInfo () {
  return fetchApiData('/api/v1/dataset/info')
}


export async function getDatasetStatistics () {
  return fetchApiData('/api/v1/dataset/statistics')
}

export async function getDatasetClassAnalysis () {
  return fetchApiData('/api/v1/dataset/class-analysis')
}

export async function getDatasetQualityReport () {
  return fetchApiData('/api/v1/dataset/quality-report')
}


export async function predictHyperspectralImage (file) {
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`${API_BASE_URL}/api/v1/predict`, {
    method: 'POST',
    body: formData
  })

  const result = await response.json().catch(() => ({}))

  if (!response.ok) {
    const message =
      typeof result.detail === 'string'
        ? result.detail
        : result.detail?.message || 'Hyperspectral prediction failed'

    throw new Error(message)
  }

  return result
}
