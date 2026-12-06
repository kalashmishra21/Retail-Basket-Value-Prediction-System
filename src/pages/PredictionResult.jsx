import { useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { Sidebar } from '../components'
import { useTheme } from '../context/ThemeContext'
import { predictionAPI } from '../services/api'

const formatValue = (value) => Number(value).toLocaleString('en-US', {
  minimumFractionDigits: 2, maximumFractionDigits: 2
})

const PredictionResult = () => {
  const navigate = useNavigate()
  const location = useLocation()
  const { isDarkMode } = useTheme()
  const [currentUser, setCurrentUser] = useState(null)
  const [prediction, setPrediction] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const user = JSON.parse(localStorage.getItem('currentUser') || 'null')
    if (!user || !localStorage.getItem('authToken')) {
      navigate('/')
      return
    }
    setCurrentUser(user)
    const load = async () => {
      try {
        const id = location.state?.predictionId || location.state?.prediction?.id
        const response = id ? await predictionAPI.getById(id) : await predictionAPI.getAll()
        setPrediction(id ? response.data : response.data[0] || null)
      } catch {
        setError('Could not load this prediction. Try again from the predictions list.')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [navigate, location.state])

  const handleLogout = () => {
    localStorage.removeItem('authToken')
    localStorage.removeItem('currentUser')
    navigate('/')
  }

  if (!currentUser) return null

  const card = isDarkMode ? 'bg-gray-800 border-gray-700 text-white' : 'bg-white border-gray-200 text-gray-900'
  const muted = isDarkMode ? 'text-gray-400' : 'text-gray-600'
  const value = prediction ? Number(prediction.predicted_value) : null
  const observed = prediction?.actual_value == null ? null : Number(prediction.actual_value)
  const difference = observed == null ? null : value - observed
  const score = prediction?.confidence == null ? null : Number(prediction.confidence)

  return (
    <div className={'retail-workspace flex min-h-screen ' + (isDarkMode ? 'dark bg-gray-900' : 'bg-gray-50')}>
      <Sidebar activeMenu="Predictions" onLogout={handleLogout} />
      <div className="min-w-0 flex-1 flex flex-col">
        <header className={'border-b px-4 sm:px-8 py-4 ' + (isDarkMode ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200')}>
          <div className="flex items-center justify-between gap-3">
            <button onClick={() => navigate('/predictions')} className={'text-sm font-medium ' + muted}>← All predictions</button>
            <span className={'text-sm font-semibold ' + (isDarkMode ? 'text-white' : 'text-gray-900')}>Prediction result</span>
          </div>
        </header>

        <main className={'flex-1 p-4 sm:p-8 ' + (isDarkMode ? 'bg-gray-900' : 'bg-gray-50')}>
          <div className="max-w-5xl">
            <h1 className={'text-2xl sm:text-3xl font-bold mb-2 ' + (isDarkMode ? 'text-white' : 'text-gray-900')}>Basket value estimate</h1>
            <p className={'text-sm mb-8 ' + muted}>The amount uses the same currency units as UnitPrice in your CSV.</p>

            {loading ? (
              <div role="status" className={'rounded-xl border p-8 ' + card}>Loading prediction…</div>
            ) : error || !prediction ? (
              <div role="alert" className={'rounded-xl border p-8 ' + card}>
                <h2 className="text-lg font-semibold mb-2">Prediction unavailable</h2>
                <p className={'text-sm mb-5 ' + muted}>{error || 'Upload a dataset and run a prediction to see a result.'}</p>
                <button onClick={() => navigate('/upload')} className="rounded-lg bg-blue-600 px-5 py-3 text-sm font-semibold text-white">Upload data</button>
              </div>
            ) : (
              <>
                <section className={'rounded-xl border p-6 sm:p-8 mb-6 ' + card} aria-label="Prediction summary">
                  <p className={'text-xs font-semibold uppercase tracking-wider mb-3 ' + muted}>Predicted basket value</p>
                  <p className="text-4xl sm:text-6xl font-bold tracking-tight break-words">{formatValue(value)}</p>
                  <p className={'text-sm mt-4 ' + muted}>Based on the latest invoice in the uploaded dataset.</p>
                  <div className="mt-8 grid grid-cols-1 sm:grid-cols-3 gap-5 border-t pt-6 border-gray-200 dark:border-gray-700">
                    <div><p className={'text-xs uppercase tracking-wide mb-1 ' + muted}>Prediction ID</p><p className="font-semibold">{prediction.prediction_id}</p></div>
                    <div><p className={'text-xs uppercase tracking-wide mb-1 ' + muted}>Processed</p><p className="font-semibold">{new Date(prediction.created_at).toLocaleString()}</p></div>
                    <div><p className={'text-xs uppercase tracking-wide mb-1 ' + muted}>Dataset rows</p><p className="font-semibold">{prediction.dataset_rows_count ?? 'Unavailable'}</p></div>
                  </div>
                </section>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 lg:gap-6 mb-6">
                  <section className={'rounded-xl border p-6 ' + card}>
                    <h2 className="text-lg font-semibold mb-2">Estimate and observed value</h2>
                    <p className={'text-sm mb-6 ' + muted}>Both values refer to the same latest invoice. This comparison is available because the CSV contains its line item prices and quantities.</p>
                    {observed == null ? <p className={'text-sm ' + muted}>Observed value is unavailable.</p> : (
                      <dl className="space-y-4">
                        <div className="flex justify-between gap-4"><dt className={muted}>Model estimate</dt><dd className="font-semibold">{formatValue(value)}</dd></div>
                        <div className="flex justify-between gap-4"><dt className={muted}>Observed invoice total</dt><dd className="font-semibold">{formatValue(observed)}</dd></div>
                        <div className="flex justify-between gap-4 border-t border-gray-200 dark:border-gray-700 pt-4"><dt className={muted}>Difference (estimate − observed)</dt><dd className="font-semibold">{difference > 0 ? '+' : ''}{formatValue(difference)}</dd></div>
                      </dl>
                    )}
                  </section>

                  <section className={'rounded-xl border p-6 ' + card}>
                    <h2 className="text-lg font-semibold mb-2">Model diagnostics</h2>
                    <p className={'text-sm mb-6 ' + muted}>These signals help review the estimate. The confidence score is a model heuristic, not a probability of being correct.</p>
                    <dl className="space-y-4">
                      <div className="flex justify-between gap-4"><dt className={muted}>Confidence score</dt><dd className="font-semibold">{score == null ? 'Unavailable' : score.toFixed(1) + ' / 100'}</dd></div>
                      <div className="flex justify-between gap-4"><dt className={muted}>Outlier flag</dt><dd className="font-semibold">{prediction.is_outlier ? 'Flagged for review' : 'Not flagged'}</dd></div>
                    </dl>
                    {prediction.is_outlier && <p className="mt-5 rounded-lg bg-amber-50 p-3 text-sm text-amber-900">This input differs from patterns seen during training. Review the source CSV before using the estimate.</p>}
                    {score != null && score < 70 && <p className="mt-5 rounded-lg bg-amber-50 p-3 text-sm text-amber-900">The model gave this estimate a low confidence score. Check the input data and compare it with the observed value.</p>}
                  </section>
                </div>

                <div className={'rounded-xl border p-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 ' + card}>
                  <div><h2 className="font-semibold">Inspect the input factors</h2><p className={'text-sm mt-1 ' + muted}>Review recorded feature values for this prediction.</p></div>
                  <button onClick={() => navigate('/explainability')} className="rounded-lg bg-blue-600 px-5 py-3 text-sm font-semibold text-white">View features →</button>
                </div>
              </>
            )}
          </div>
        </main>
      </div>
    </div>
  )
}

export default PredictionResult
