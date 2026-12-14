import { useState } from 'react'
import './HyperspectralUpload.css'

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export default function HyperspectralUpload () {
  const [file, setFile] = useState(null)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  const handleFileChange = event => {
    const selectedFile = event.target.files?.[0]

    setResult(null)
    setError('')

    if (!selectedFile) {
      setFile(null)
      return
    }

    const extension = selectedFile.name.split('.').pop().toLowerCase()

    if (!['tif', 'tiff'].includes(extension)) {
      setFile(null)
      setError('Please select a .tif or .tiff file.')
      event.target.value = ''
      return
    }

    setFile(selectedFile)
  }

  const handleUpload = async event => {
    event.preventDefault()

    if (!file) {
      setError('Please select a hyperspectral TIFF file first.')
      return
    }

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const formData = new FormData()
      formData.append('file', file)

      const response = await fetch(
        `${API_BASE_URL}/api/v1/upload/validate`,
        {
          method: 'POST',
          body: formData
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          data.detail?.message || 'File validation failed.'
        )
      }

      setResult(data)
    } catch (err) {
      setError(
        err.message || 'Unable to connect to the TerraSpectra backend.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className='page-content upload-page'>
      <div className='upload-header'>
        <span className='upload-eyebrow'>DATA MANAGEMENT</span>
        <h1>Hyperspectral Image Upload</h1>
        <p>
          Upload a hyperspectral TIFF image and validate its format
          through the TerraSpectra backend.
        </p>
      </div>

      <div className='upload-warning'>
        <strong>Pipeline compatibility notice</strong>
        <p>
          This validation endpoint currently accepts 32 x 32 TIFF images
          with 125 or 126 uint16 bands. It is not yet compatible with the
          main 64 x 64, 100-band, five-class pipeline.
        </p>
      </div>

      <section className='upload-card'>
        <div className='upload-card-heading'>
          <h2>Select Hyperspectral Image</h2>
          <p>Supported file formats: TIFF and TIF</p>
        </div>

        <form onSubmit={handleUpload}>
          <label className='upload-dropzone'>
            <span className='upload-icon'>?</span>
            <strong>Choose a hyperspectral TIFF file</strong>
            <span>Click here to browse your computer</span>
            <input
              type='file'
              accept='.tif,.tiff,image/tiff'
              onChange={handleFileChange}
            />
          </label>

          {file && (
            <div className='upload-file-info'>
              <div>
                <strong>{file.name}</strong>
                <span>{(file.size / (1024 * 1024)).toFixed(2)} MB</span>
              </div>
              <button
                type='button'
                onClick={() => {
                  setFile(null)
                  setResult(null)
                  setError('')
                }}
              >
                Remove
              </button>
            </div>
          )}

          <button
            className='upload-submit'
            type='submit'
            disabled={!file || loading}
          >
            {loading ? 'Validating image...' : 'Validate Image'}
          </button>
        </form>

        {error && (
          <div className='upload-error' role='alert'>
            <strong>Validation failed</strong>
            <p>{error}</p>
          </div>
        )}

        {result && (
          <div className='upload-success' role='status'>
            <h3>? Image validation successful</h3>
            <p>{result.message}</p>

            <div className='upload-result-grid'>
              <div>
                <span>Filename</span>
                <strong>{result.filename}</strong>
              </div>
              <div>
                <span>Image dimensions</span>
                <strong>
                  {result.image.width} x {result.image.height}
                </strong>
              </div>
              <div>
                <span>Spectral bands</span>
                <strong>{result.image.spectral_bands}</strong>
              </div>
              <div>
                <span>Pixel type</span>
                <strong>{result.image.pixel_type}</strong>
              </div>
              <div>
                <span>Image format</span>
                <strong>{result.image.format}</strong>
              </div>
              <div>
                <span>Prediction status</span>
                <strong>Not run</strong>
              </div>
            </div>

            <p className='upload-prediction-note'>
              The image passed format validation. Crop disease prediction
              has not been performed.
            </p>
          </div>
        )}
      </section>

      <section className='upload-requirements'>
        <h2>Current API validation requirements</h2>
        <ul>
          <li>File type: TIFF (.tif or .tiff)</li>
          <li>Maximum file size: 5 MB</li>
          <li>Image dimensions: 32 x 32 pixels</li>
          <li>Spectral bands: 125 or 126</li>
          <li>Pixel data type: uint16</li>
          <li>Image must contain valid, non-zero spectral data</li>
        </ul>
      </section>
    </main>
  )
}
