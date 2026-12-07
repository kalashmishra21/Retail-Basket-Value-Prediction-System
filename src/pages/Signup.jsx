import BasketScene from '../components/BasketScene'
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { authAPI } from '../services/api'

const Signup = () => {
  useEffect(() => { authAPI.warmup().catch(() => {}) }, [])
  const navigate = useNavigate()
  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
    confirmPassword: '',
  })
  const [showPassword, setShowPassword] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [errors, setErrors] = useState({})

  const handleChange = (event) => {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
    setErrors((current) => ({ ...current, [name]: '', general: '' }))
  }

  const handleSubmit = async (event) => {
    event.preventDefault()

    const nextErrors = {}
    const trimmedName = form.name.trim()
    const email = form.email.trim().toLowerCase()
    if (!trimmedName) nextErrors.name = 'Enter your full name.'
    if (!email) nextErrors.email = 'Enter your email address.'
    if (form.password.length < 8 || !/[A-Z]/.test(form.password)
      || !/[a-z]/.test(form.password) || !/[0-9]/.test(form.password)
      || !/[^A-Za-z0-9]/.test(form.password)) {
      nextErrors.password = 'Use 8 or more characters with uppercase, lowercase, a number and a symbol.'
    }
    if (form.password !== form.confirmPassword) {
      nextErrors.confirmPassword = 'Passwords do not match.'
    }
    setErrors(nextErrors)
    if (Object.keys(nextErrors).length) return

    setIsLoading(true)
    try {
      const nameParts = trimmedName.split(/\s+/)
      const response = await authAPI.register({
        email,
        password: form.password,
        confirm_password: form.confirmPassword,
        first_name: nameParts[0],
        last_name: nameParts.slice(1).join(' '),
      })
      if (typeof response.data !== 'object' || !response.data?.token || !response.data?.user) {
        setErrors({ general: 'The website responded, but its account API is not connected to Django. Set VITE_API_URL to the backend address in Vercel, then redeploy.' })
        return
      }
      const user = response.data.user
      localStorage.setItem('authToken', response.data.token)
      localStorage.setItem('currentUser', JSON.stringify({
        ...user,
        api_key: undefined,
        name: user.full_name || trimmedName,
      }))
      navigate('/dashboard')
    } catch (requestError) {
      const data = requestError.response?.data
      if (data?.email) {
        setErrors({ email: Array.isArray(data.email) ? data.email[0] : data.email })
      } else if (data?.password) {
        setErrors({ password: Array.isArray(data.password) ? data.password[0] : data.password })
      } else if (data?.confirm_password) {
        setErrors({ confirmPassword: Array.isArray(data.confirm_password) ? data.confirm_password[0] : data.confirm_password })
      } else if (!requestError.response) {
        setErrors({ general: 'The account service could not be reached. The backend may be offline or not connected to this website.' })
      } else if (requestError.response.status === 404) {
        setErrors({ general: 'This website is missing its backend API connection. Configure VITE_API_URL with the Django API address and redeploy.' })
      } else if (requestError.response.status >= 500) {
        setErrors({ general: 'The backend received the request but could not create the account. Check that database migrations have run and review the backend logs.' })
      } else if (data?.detail) {
        setErrors({ general: data.detail })
      } else {
        setErrors({ general: 'Account could not be created. Review the form and try again.' })
      }
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <main className="retail-login">
      <div className="retail-login-layout">
        <section className="retail-login-intro" aria-labelledby="signup-intro-title">
          <div className="retail-brand">
            <span className="retail-brand-mark" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
                <path strokeLinecap="round" strokeLinejoin="round" d="M3 10h18l-2 9H5l-2-9Zm4 0 5-6 5 6m-8 4v2m6-2v2" />
              </svg>
            </span>
            Retail Basket Predictor
          </div>
          <div>
            <h1 id="signup-intro-title">Turn transaction data into clearer decisions.</h1>
            <p>Create an account to upload retail data, forecast basket values and review each result.</p>
          </div>
          <BasketScene />
        </section>

        <section className="retail-login-card" aria-labelledby="signup-title">
          <h2 id="signup-title">Create account</h2>
          <p className="retail-login-hint">Get started with your retail prediction workspace.</p>
          {errors.general && <p className="retail-form-error" role="alert" aria-live="polite">{errors.general}</p>}
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="retail-form-label" htmlFor="signup-name">Full name</label>
              <input
                className="retail-form-input"
                id="signup-name"
                name="name"
                type="text"
                value={form.name}
                onChange={handleChange}
                autoComplete="name"
                aria-invalid={Boolean(errors.name)}
                aria-describedby={errors.name ? 'signup-name-error' : undefined}
              />
              {errors.name && <p id="signup-name-error" className="retail-field-error">{errors.name}</p>}
            </div>
            <div>
              <label className="retail-form-label" htmlFor="signup-email">Email address</label>
              <input
                className="retail-form-input"
                id="signup-email"
                name="email"
                type="email"
                value={form.email}
                onChange={handleChange}
                autoComplete="email"
                aria-invalid={Boolean(errors.email)}
                aria-describedby={errors.email ? 'signup-email-error' : undefined}
              />
              {errors.email && <p id="signup-email-error" className="retail-field-error">{errors.email}</p>}
            </div>
            <div>
              <label className="retail-form-label" htmlFor="signup-password">Password</label>
              <div className="relative">
                <input
                  className="retail-form-input pr-20"
                  id="signup-password"
                  name="password"
                  type={showPassword ? 'text' : 'password'}
                  value={form.password}
                  onChange={handleChange}
                  autoComplete="new-password"
                  aria-invalid={Boolean(errors.password)}
                  aria-describedby={errors.password ? 'signup-password-error' : 'signup-password-help'}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="retail-password-toggle"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? 'Hide' : 'Show'}
                </button>
              </div>
              <p id="signup-password-help" className="retail-field-hint">8+ characters, uppercase, lowercase, number and symbol.</p>
              {errors.password && <p id="signup-password-error" className="retail-field-error">{errors.password}</p>}
            </div>
            <div>
              <label className="retail-form-label" htmlFor="signup-confirm">Confirm password</label>
              <input
                className="retail-form-input"
                id="signup-confirm"
                name="confirmPassword"
                type={showPassword ? 'text' : 'password'}
                value={form.confirmPassword}
                onChange={handleChange}
                autoComplete="new-password"
                aria-invalid={Boolean(errors.confirmPassword)}
                aria-describedby={errors.confirmPassword ? 'signup-confirm-error' : undefined}
              />
              {errors.confirmPassword && <p id="signup-confirm-error" className="retail-field-error">{errors.confirmPassword}</p>}
            </div>
            <button type="submit" disabled={isLoading} className="retail-primary-button">
              {isLoading ? 'Creating account…' : 'Create account'}
            </button>
          </form>
          <p className="mt-5 text-center text-sm text-gray-600">
            Already have an account? <Link className="font-semibold text-teal-800 hover:underline" to="/">Sign in</Link>
          </p>
        </section>
      </div>
    </main>
  )
}

export default Signup
