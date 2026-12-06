import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useTheme } from '../context/ThemeContext'
import { Sidebar } from '../components'
import { authAPI, userAPI } from '../services/api'

const Settings = () => {
  const navigate = useNavigate()
  const { isDarkMode } = useTheme()
  const [currentUser, setCurrentUser] = useState(null)
  const [formData, setFormData] = useState({
    fullName: '',
    email: '',
    professionalRole: '',
    department: ''
  })
  const [apiKey, setApiKey] = useState('')
  const [showApiKey, setShowApiKey] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [isRotating, setIsRotating] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [notifications, setNotifications] = useState({
    modelPerformance: true,
    dataValidation: false
  })
  const [successMessage, setSuccessMessage] = useState('')

  useEffect(() => {
    // Check if user is logged in
    const user = JSON.parse(localStorage.getItem('currentUser'))
    if (!user) {
      navigate('/')
      return
    }
    setCurrentUser(user)
    Promise.all([userAPI.getProfile(), userAPI.getNotifications()]).then(([profile, preferences]) => {
      const data = profile.data
      setFormData({
        fullName: data.full_name || '', email: data.email || '',
        professionalRole: data.professional_role || '', department: data.department || ''
      })
      setApiKey(data.api_key || '')
      setCurrentUser({ ...data, name: data.full_name })
      setNotifications({
        modelPerformance: preferences.data.model_performance_alerts,
        dataValidation: preferences.data.data_validation_reports
      })
      localStorage.setItem('currentUser', JSON.stringify({ ...data, api_key: undefined, name: data.full_name }))
    }).catch(() => setErrorMessage('Could not load your settings. Please refresh and try again.'))
  }, [navigate])

  /**
   * Show success message temporarily
   * Displays success notification and auto-hides after 3 seconds
   */
  const showSuccess = (message) => {
    setSuccessMessage(message)
    setTimeout(() => setSuccessMessage(''), 3000)
  }

  const handleLogout = async () => {
    try { await authAPI.logout() } catch { /* Clear local credentials even if the server is unavailable. */ }
    localStorage.removeItem('currentUser')
    localStorage.removeItem('authToken')
    navigate('/')
  }

  /**
   * Handle save changes
   * Updates user profile data in localStorage including professional role and department
   */
  const handleSaveChanges = async () => {
    setIsSaving(true)
    setErrorMessage('')
    try {
      const nameParts = formData.fullName.trim().split(/\s+/)
      const response = await userAPI.updateProfile({
        first_name: nameParts.shift() || '', last_name: nameParts.join(' '),
        email: formData.email.trim(), professional_role: formData.professionalRole.trim(),
        department: formData.department.trim()
      })
      const updatedUser = { ...response.data, api_key: undefined, name: response.data.full_name }
      localStorage.setItem('currentUser', JSON.stringify(updatedUser))
      setCurrentUser(updatedUser)
      showSuccess('Profile saved successfully.')
    } catch (error) {
      setErrorMessage(error.response?.data?.email?.[0] || 'Could not save your profile. Please try again.')
    } finally {
      setIsSaving(false)
    }
  }

  /**
   * Generate new API key
   * Creates unique API key with 'ro_live_' prefix
   */
  const handleGenerateNewKey = async () => {
    if (!window.confirm('Generate a new API key? Your current key will stop working immediately.')) return
    setIsRotating(true)
    setErrorMessage('')
    try {
      const response = await userAPI.generateApiKey()
      setApiKey(response.data.api_key)
      setShowApiKey(true)
      showSuccess('New API key generated. Update any integrations using the old key.')
    } catch {
      setErrorMessage('Could not generate a new key. Please try again.')
    } finally {
      setIsRotating(false)
    }
  }

  /**
   * Copy API key to clipboard
   * Uses navigator clipboard API to copy key
   */
  const handleCopyKey = async () => {
    try {
      await navigator.clipboard.writeText(apiKey)
      showSuccess('API key copied to clipboard.')
    } catch {
      setErrorMessage('Clipboard access failed. Reveal the key to copy it manually.')
    }
  }

  const handleNotificationChange = async (key) => {
    const field = key === 'modelPerformance' ? 'model_performance_alerts' : 'data_validation_reports'
    const nextValue = !notifications[key]
    setErrorMessage('')
    try {
      await userAPI.updateNotifications({ [field]: nextValue })
      setNotifications((previous) => ({ ...previous, [key]: nextValue }))
      showSuccess('Preference saved.')
    } catch {
      setErrorMessage('Could not save this preference. Please try again.')
    }
  }

  const handleLogoutFromSystem = () => {
    if (confirm('Are you sure you want to logout from the system?')) {
      handleLogout()
    }
  }

  if (!currentUser) {
    return null
  }

  return (
    <div className={`flex min-h-screen ${isDarkMode ? 'dark bg-gray-900' : 'bg-gray-50'}`}>
      <Sidebar currentUser={currentUser} activeMenu="Settings" onLogout={handleLogout} />

      {/* Main Content */}
      <div className="min-w-0 flex-1 flex flex-col">
        {/* Header */}
        <header className={`${isDarkMode ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'} border-b px-4 sm:px-8 py-4`}>
          <div className="flex items-center justify-between">
            <div className={`flex items-center space-x-2 text-sm ${isDarkMode ? 'text-gray-400' : 'text-gray-600'}`}>
              <span>›</span>
              <span className={`font-medium ${isDarkMode ? 'text-white' : 'text-gray-900'}`}>Settings</span>
            </div>
            <div className="flex items-center space-x-4">
              <div 
                onClick={() => navigate('/settings')}
                className="w-8 h-8 bg-gradient-to-br from-blue-600 to-purple-600 rounded-full flex items-center justify-center text-white text-sm font-medium cursor-pointer hover:opacity-80 transition"
                title="Go to Settings"
              >
                {currentUser?.name?.charAt(0)?.toUpperCase() || 'U'}
              </div>
            </div>
          </div>
        </header>

        {/* Settings Content */}
        <main className={`flex-1 p-4 sm:p-8 ${isDarkMode ? 'bg-gray-900' : 'bg-gray-50'}`}>
          {/* Success Message */}
          {successMessage && (
            <div className="mb-6 bg-green-50 border border-green-200 rounded-lg p-4 flex items-center space-x-3">
              <svg className="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <p className="text-sm text-green-800 font-medium">{successMessage}</p>
            </div>
          )}
          {errorMessage && <div role="alert" className="mb-6 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800">{errorMessage}</div>}

          <div className="max-w-4xl">
            <h1 className={`text-2xl font-bold ${isDarkMode ? 'text-white' : 'text-gray-900'} mb-2`}>Account Settings</h1>
            <p className={`text-sm ${isDarkMode ? 'text-gray-400' : 'text-gray-600'} mb-8`}>Manage your profile, API access, and system preferences.</p>

            {/* Profile Information */}
            <div className={`${isDarkMode ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'} rounded-xl border p-6 mb-6`}>
              <div className="flex items-center space-x-2 mb-4">
                <svg className="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                </svg>
                <h2 className={`text-lg font-bold ${isDarkMode ? 'text-white' : 'text-gray-900'}`}>Profile Information</h2>
              </div>
              <p className={`text-sm ${isDarkMode ? 'text-gray-400' : 'text-gray-600'} mb-6`}>Update your personal details and how you appear in the system reports.</p>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 mb-6">
                {[
                  { label: 'Full Name', key: 'fullName', type: 'text' },
                  { label: 'Email Address', key: 'email', type: 'email' },
                  { label: 'Professional Role', key: 'professionalRole', type: 'text' },
                  { label: 'Department', key: 'department', type: 'text' },
                ].map(({ label, key, type }) => (
                  <div key={key}>
                    <label htmlFor={`profile-${key}`} className={`block text-sm font-medium ${isDarkMode ? 'text-gray-300' : 'text-gray-700'} mb-2`}>{label}</label>
                    <input id={`profile-${key}`} type={type} value={formData[key]}
                      onChange={(e) => setFormData({ ...formData, [key]: e.target.value })}
                      className={`block w-full px-3 py-2.5 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm ${isDarkMode ? 'bg-gray-700 border-gray-600 text-white' : 'border-gray-300 text-gray-900'}`}
                    />
                  </div>
                ))}
              </div>

              <div className="flex justify-end">
                <button onClick={handleSaveChanges} disabled={isSaving}
                  className="px-6 py-2.5 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 transition flex items-center space-x-2">
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3 3m0 0l-3-3m3 3V4" />
                  </svg>
                  <span>{isSaving ? 'Saving…' : 'Save Changes'}</span>
                </button>
              </div>
            </div>

            {/* API Configuration */}
            <div className={`${isDarkMode ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'} rounded-xl border p-6 mb-6`}>
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center space-x-2">
                  <svg className="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z" />
                  </svg>
                  <h2 className={`text-lg font-bold ${isDarkMode ? 'text-white' : 'text-gray-900'}`}>API Configuration</h2>
                </div>
              </div>
              <p className={`text-sm ${isDarkMode ? 'text-gray-400' : 'text-gray-600'} mb-6`}>Use this key to authenticate with our REST API. Keep this key secret and secure.</p>
              <div>
                <label htmlFor="settings-api-key" className={`block text-sm font-medium ${isDarkMode ? 'text-gray-300' : 'text-gray-700'} mb-2`}>Current API Key</label>
                <div className="flex flex-col sm:flex-row gap-3">
                  <div className="flex-1 relative">
                    <input id="settings-api-key" type={showApiKey ? 'text' : 'password'} value={apiKey} readOnly
                      className={`block w-full px-3 py-2.5 border rounded-lg text-sm font-mono ${isDarkMode ? 'bg-gray-700 border-gray-600 text-gray-300' : 'bg-gray-50 border-gray-300 text-gray-900'}`}
                    />
                    <button type="button" aria-label="Copy API key" onClick={handleCopyKey} disabled={!apiKey} className="absolute inset-y-0 right-0 pr-3 flex items-center text-gray-400 hover:text-gray-600">
                      <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                      </svg>
                    </button>
                  </div>
                  <button type="button" onClick={() => setShowApiKey(value => !value)} className={`px-4 py-2.5 border rounded-lg text-sm font-medium ${isDarkMode ? 'border-gray-600 text-white' : 'border-gray-300 text-gray-700'}`}>{showApiKey ? 'Hide' : 'Reveal'}</button>
                  <button onClick={handleGenerateNewKey} disabled={isRotating}
                    className={`px-4 py-2.5 border rounded-lg text-sm font-medium transition flex items-center space-x-2 ${isDarkMode ? 'border-gray-600 text-gray-300 hover:bg-gray-700' : 'border-gray-300 text-gray-700 hover:bg-gray-50'}`}>
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                    </svg>
                    <span>{isRotating ? 'Generating…' : 'Generate New Key'}</span>
                  </button>
                </div>
                <p className="text-xs text-gray-500 mt-2">Generating a new key immediately invalidates the old one.</p>
              </div>
            </div>

            {/* Notifications */}
            <div className={`${isDarkMode ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'} rounded-xl border p-6 mb-6`}>
              <div className="flex items-center space-x-2 mb-4">
                <svg className="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
                </svg>
                <h2 className={`text-lg font-bold ${isDarkMode ? 'text-white' : 'text-gray-900'}`}>Notifications</h2>
              </div>
              <p className={`text-sm ${isDarkMode ? 'text-gray-400' : 'text-gray-600'} mb-6`}>Save your alert preferences. Email delivery is not enabled yet.</p>
              <div className="space-y-4">
                {[
                  { key: 'modelPerformance', label: 'Model Performance Alerts', sub: 'Preference for model quality alerts' },
                  { key: 'dataValidation', label: 'Data Validation Reports', sub: 'Preference for dataset validation reports' },
                ].map(({ key, label, sub }) => (
                  <div key={key} className={`flex items-center justify-between py-3 border-b ${isDarkMode ? 'border-gray-700' : 'border-gray-200'} last:border-0`}>
                    <div>
                      <p className={`text-sm font-medium ${isDarkMode ? 'text-white' : 'text-gray-900'}`}>{label}</p>
                      <p className={`text-xs ${isDarkMode ? 'text-gray-400' : 'text-gray-500'}`}>{sub}</p>
                    </div>
                    <button type="button" role="switch" aria-checked={notifications[key]} aria-label={label} onClick={() => handleNotificationChange(key)}
                      className={`relative inline-flex h-6 w-11 items-center rounded-full transition ${notifications[key] ? 'bg-blue-600' : 'bg-gray-300'}`}>
                      <span className={`inline-block h-4 w-4 transform rounded-full bg-white transition ${notifications[key] ? 'translate-x-6' : 'translate-x-1'}`} />
                    </button>
                  </div>
                ))}
              </div>
            </div>

            {/* System Access */}
            <div className={`${isDarkMode ? 'bg-red-900/30 border-red-800' : 'bg-red-50 border-red-200'} rounded-xl border p-6`}>
              <h2 className={`text-lg font-bold ${isDarkMode ? 'text-red-400' : 'text-red-900'} mb-2`}>System Access</h2>
              <p className={`text-sm ${isDarkMode ? 'text-gray-400' : 'text-gray-700'} mb-4`}>Sign out of your account to end the current session.</p>
              <button onClick={handleLogoutFromSystem}
                className="px-6 py-2.5 bg-red-600 text-white rounded-lg text-sm font-medium hover:bg-red-700 transition flex items-center space-x-2">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                </svg>
                <span>Logout from System</span>
              </button>
            </div>
          </div>

          <div className={`mt-8 flex items-center justify-between text-xs ${isDarkMode ? 'text-gray-500' : 'text-gray-500'}`}>
            <p>Retail Basket Value Prediction System</p>
          </div>
        </main>
      </div>
    </div>
  )
}

export default Settings
