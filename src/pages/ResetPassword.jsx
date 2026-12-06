import BasketScene from '../components/BasketScene'
import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { authAPI } from '../services/api'

const ResetPassword = () => {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const uid = searchParams.get('uid')
  const token = searchParams.get('token')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)

  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')

    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }

    setIsLoading(true)
    try {
      await authAPI.resetPassword({ uid, token, password })
      setSuccess(true)
    } catch (requestError) {
      setError(requestError.response?.data?.error || 'Unable to reset your password. Please try again.')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <main className="retail-login">
      <div className="retail-login-layout">
        <section className="retail-login-intro" aria-labelledby="reset-intro-title">
          <div className="retail-brand">
            <span className="retail-brand-mark" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                <path strokeLinecap="round" strokeLinejoin="round" d="M3 10h18l-2 9H5l-2-9Zm4 0 5-6 5 6m-8 4v2m6-2v2" />
              </svg>
            </span>
            Retail Basket Predictor
          </div>
          <div>
            <h1 id="reset-intro-title">Get back to your insights.</h1>
            <p>Choose a new password to access your predictions and transaction history.</p>
          </div>
          <BasketScene />
        </section>

        <section className="retail-login-card" aria-labelledby="reset-form-title">
          <h2 id="reset-form-title">Reset password</h2>
          {success ? (
            <div className="mt-6 space-y-5" role="status">
              <p>Your password has been changed. Sign in to continue.</p>
              <button type="button" onClick={() => navigate('/')} className="retail-primary-button">
                Go to sign in
              </button>
            </div>
          ) : !uid || !token ? (
            <div className="mt-6 space-y-5" role="alert">
              <p className="text-red-700">This reset link is incomplete. Request a new link from the sign-in page.</p>
              <button type="button" onClick={() => navigate('/')} className="retail-primary-button">
                Go to sign in
              </button>
            </div>
          ) : (
            <>
              <p className="retail-login-hint">Enter a new password for your account.</p>
              {error && <p role="alert" className="retail-form-error">{error}</p>}
              <form onSubmit={handleSubmit} className="space-y-5">
                <div>
                  <label htmlFor="new-password" className="retail-form-label">New password</label>
                  <div className="relative">
                    <input
                      id="new-password"
                      type={showPassword ? 'text' : 'password'}
                      value={password}
                      onChange={(event) => setPassword(event.target.value)}
                      autoComplete="new-password"
                      required
                      minLength={8}
                      className="retail-form-input pr-20"
                      aria-describedby="password-help"
                    />
                    <button
                      type="button"
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                      onClick={() => setShowPassword(!showPassword)}
                      className="retail-password-toggle"
                    >
                      {showPassword ? 'Hide' : 'Show'}
                    </button>
                  </div>
                  <p id="password-help" className="mt-2 text-sm text-gray-600">At least 8 characters.</p>
                </div>
                <div>
                  <label htmlFor="confirm-password" className="retail-form-label">Confirm new password</label>
                  <input
                    id="confirm-password"
                    type={showPassword ? 'text' : 'password'}
                    value={confirmPassword}
                    onChange={(event) => setConfirmPassword(event.target.value)}
                    autoComplete="new-password"
                    required
                    className="retail-form-input"
                  />
                </div>
                <button type="submit" disabled={isLoading} className="retail-primary-button">
                  {isLoading ? 'Updating password…' : 'Update password'}
                </button>
              </form>
            </>
          )}
        </section>
      </div>
    </main>
  )
}

export default ResetPassword
