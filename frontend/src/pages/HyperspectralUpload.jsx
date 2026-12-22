import { useRef, useState } from 'react'
import { predictHyperspectralImage } from '../services/api'
import './HyperspectralUpload.css'

export default function HyperspectralUpload () {
  const fileInputRef = useRef(null)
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

    if (selectedFile.size > 5 * 1024 * 1024) {
      setFile(null)
      setError('File size must not exceed 5 MB.')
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
      const response = await predictHyperspectralImage(file)

      if (!response.success || !response.data) {
        throw new Error(
          response.error || 'The ML service could not generate a prediction.'
        )
      }

      setResult(response)
    } catch (err) {
      setError(
        err.message || 'Unable to connect to the TerraSpectra prediction service.'
      )
    } finally {
      setLoading(false)
    }
  }

  const prediction = result?.data
  const model = result?.model

  return (
    <main className='page-content upload-page'>
      <div className='upload-header'>
        <span className='upload-eyebrow'>AI-POWERED ANALYSIS</span>
        <h1>Hyperspectral Image Upload</h1>
        <p>
          Upload a Wheat hyperspectral TIFF image to run disease
          classification using the trained Hybrid CNN-ViT model.
        </p>
      </div>

      <div className='upload-warning'>
        <strong>Model compatibility and scope</strong>
        <p>
          This inference model is trained for Wheat classification with
          three classes: Healthy, Rust, and Other. It accepts 32 x 32
          TIFF images with 125 spectral bands, or 126 bands when the
          additional final band contains the supported discard value.
          It does not predict diseases for the Maize dashboard demo.
        </p>
      </div>

      <section className='upload-card'>
        <div className='upload-card-heading'>
          <h2>Select Hyperspectral Image</h2>
          <p>Supported file formats: TIFF and TIF · Maximum size: 5 MB</p>
        </div>

        <form onSubmit={handleUpload}>
          <label className='upload-dropzone'>
            <span className='upload-icon'>↑</span>
            <strong>Choose a Wheat hyperspectral TIFF file</strong>
            <span>Click here to browse your computer</span>
            <input
              type='file'
              ref={fileInputRef}
              accept='.tif,.tiff,image/tiff'
              onChange={handleFileChange}
              disabled={loading}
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
                disabled={loading}
                onClick={() => {
                  setFile(null)
                  fileInputRef.current.value = ''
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
            {loading ? 'Running AI prediction...' : 'Run Disease Prediction'}
          </button>
        </form>

        {loading && (
          <div className='upload-prediction-note' role='status'>
            Processing the hyperspectral image. Please wait while the
            trained model generates its prediction.
          </div>
        )}

        {error && (
          <div className='upload-error' role='alert'>
            <strong>Prediction failed</strong>
            <p>{error}</p>
          </div>
        )}

        {result && prediction && (
          <div className='upload-success' role='status'>
            <h3>AI prediction completed</h3>
            <p>
              The uploaded image was successfully processed by the
              Wheat Hybrid CNN-ViT model.
            </p>

            <div className='upload-result-grid'>
              <div>
                <span>Uploaded filename</span>
                <strong>{file?.name || prediction.image_name}</strong>
              </div>
              <div>
                <span>Crop</span>
                <strong>{prediction.crop}</strong>
              </div>
              <div>
                <span>Predicted class</span>
                <strong>{prediction.predicted_class}</strong>
              </div>
              <div>
                <span>Confidence</span>
                <strong>
                  {Number(prediction.confidence_percentage).toFixed(2)}%
                </strong>
              </div>
              <div>
                <span>Model architecture</span>
                <strong>{model.architecture}</strong>
              </div>
              <div>
                <span>Spectral bands used</span>
                <strong>{model.spectral_bands}</strong>
              </div>
              <div>
                <span>Validation accuracy</span>
                <strong>
                  {(model.validation_accuracy * 100).toFixed(2)}%
                </strong>
              </div>
              <div>
                <span>Processing time</span>
                <strong>
                  {Number(result.processing_time_ms).toFixed(2)} ms
                </strong>
              </div>
            </div>

            <div className='upload-probabilities'>
              <h3>Class Probability Distribution</h3>

              {Object.entries(prediction.class_probabilities).map(
                ([className, probability]) => (
                  <div className='upload-probability-row' key={className}>
                    <div className='upload-probability-label'>
                      <span>{className}</span>
                      <strong>
                        {(probability * 100).toFixed(2)}%
                      </strong>
                    </div>
                    <div className='upload-probability-track'>
                      <div
                        className='upload-probability-fill'
                        style={{
                          width: `${Math.max(0, Math.min(100, probability * 100))}%`
                        }}
                      />
                    </div>
                  </div>
                )
              )}
            </div>

            <p className='upload-prediction-note'>
              Experimental model output only. Confidence is not calibrated,
              and the prediction is not a confirmed crop disease diagnosis.
              Validation accuracy is measured on the supplied validation
              dataset and does not guarantee this individual prediction.
            </p>

            <p className='upload-prediction-note'>
              Model checkpoint: {model.checkpoint} · Device: {model.device}
            </p>
          </div>
        )}
      </section>

      <section className='upload-requirements'>
        <h2>Current Model Input Requirements</h2>
        <ul>
          <li>Crop supported: Wheat</li>
          <li>File type: TIFF (.tif or .tiff)</li>
          <li>Maximum file size: 5 MB</li>
          <li>Image dimensions: 32 x 32 pixels</li>
          <li>Spectral bands: 125 or 126 (supported discard band only)</li>
          <li>Pixel data type: uint16</li>
          <li>Classes: Healthy, Rust, Other</li>
        </ul>
      </section>
    </main>
  )
}
