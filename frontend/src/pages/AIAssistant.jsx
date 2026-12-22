import { useState } from 'react'
import { askAI } from '../services/api'
import { farmZones } from '../data/farmData'
export default function AIAssistant ({ selectedZone }) {
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState('')
  const [loading, setLoading] = useState(false)

  const quickQuestions = selectedZone
    ? [
        `What is the risk level of ${selectedZone.zone}?`,
        `Why is ${selectedZone.zone} at risk?`,
        `What should I monitor in ${selectedZone.zone}?`,
        `Explain the AI confidence for ${selectedZone.zone}`
      ]
    : [
        'Which zone has the highest disease risk?',
        'What does the risk score mean?',
        'How does hyperspectral analysis detect disease?',
        'How should I monitor high-risk zones?'
      ]

    const handleAskAI = async questionText => {
    const currentQuestion = questionText || question

    if (!currentQuestion.trim()) {
      return
    }

    setQuestion(currentQuestion)
    setLoading(true)
    setAnswer('')

    try {
      const response = await askAI(currentQuestion, selectedZone, farmZones)

      setAnswer(
        response.answer ||
        'The AI service returned a response without an answer.'
      )
    } catch (error) {
      setAnswer(
        'AI service is currently unavailable. Please try again later.'
      )
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = event => {
    if (event.key === 'Enter') {
      handleAskAI()
    }
  }

  return (
    <main className='page-content ai-page'>

      <div className='page-heading'>
        <div>
          <span className='page-label'>TERRASPECTRA AI</span>

          <h2>AI Crop Health Assistant</h2>

          <p>
            Ask questions about crop health, disease risk, and hyperspectral
            analysis.
          </p>
        </div>
      </div>

      <section className='ai-chat-container'>

        <div className='ai-welcome'>
          <div className='ai-large-icon'>🤖</div>

          <h3>Welcome to TerraSpectra AI</h3>

          <p>
            I can help you understand crop health and disease-risk information
            from the hyperspectral analysis.
          </p>
        </div>

        {selectedZone && (
          <div className='selected-zone-context'>
            <strong>📍 {selectedZone.zone} selected</strong>

            <span>
              Risk: {selectedZone.score}% • {selectedZone.risk.toUpperCase()}
            </span>
          </div>
        )}

        <div className='quick-question-section'>

          <span>QUICK QUESTIONS</span>

          <div className='quick-question-list'>

            {quickQuestions.map(questionItem => (
              <button
                key={questionItem}
                type='button'
                className='quick-question-button'
                onClick={() => handleAskAI(questionItem)}
                disabled={loading}
              >
                {questionItem}
              </button>
            ))}

          </div>

        </div>

        {answer && (
          <div className='ai-response'>

            <div className='ai-response-icon'>🤖</div>

            <div>
              <strong>TerraSpectra AI</strong>

              <p>{answer}</p>
            </div>

          </div>
        )}

        <div className='ai-input-area'>

          <input
            type='text'
            value={question}
            onChange={event => setQuestion(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={
              selectedZone
                ? `Ask about ${selectedZone.zone}...`
                : 'Ask about crop health or disease risk...'
            }
          />

          <button
            type='button'
            onClick={() => handleAskAI()}
            disabled={loading}
          >
            {loading ? 'Analyzing...' : 'Ask AI →'}
          </button>

        </div>

      </section>

    </main>
  )
}