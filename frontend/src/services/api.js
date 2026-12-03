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
  const response = await fetch(`${API_BASE_URL}/data/summary`)

  if (!response.ok) {
    throw new Error('Failed to fetch farm summary')
  }

  return response.json()
}

export async function getFarmPreview () {
  const response = await fetch(`${API_BASE_URL}/data/preview`)

  if (!response.ok) {
    throw new Error('Failed to fetch farm data')
  }

  return response.json()
}

export async function askAI (question, zone = null) {
  const zoneContext = zone
    ? {
        zone: zone.zone,
        riskScore: zone.score,
        riskLevel: zone.risk,
        diseaseRisk: zone.disease,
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
      zone: zoneContext
    })
  })

  if (!response.ok) {
    throw new Error('AI request failed')
  }

  return response.json()
}