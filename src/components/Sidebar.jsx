import { useNavigate } from 'react-router-dom'
import { useTheme } from '../context/ThemeContext'

/**
 * Reusable Sidebar Component
 * Used across all pages for consistent navigation
 * 
 * Props:
 * - activeMenu: Current active menu item (string)
 * - onLogout: Logout handler function
 */
const Sidebar = ({ activeMenu, onLogout }) => {
  const navigate = useNavigate()
  const { isDarkMode } = useTheme()

  const menuItems = [
    { icon: 'M3 3h8v8H3zM13 3h8v5h-8zM13 10h8v11h-8zM3 13h8v8H3z', label: 'Dashboard', path: '/dashboard' },
    { icon: 'M12 16V3m0 0 4 4m-4-4L8 7M4 16v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4', label: 'Upload Data', path: '/upload' },
    { icon: 'M8 4h11a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2ZM3 8h3m-3 5h3m-3 5h3m6-9h5m-5 4h5m-5 4h3', label: 'Predictions', path: '/predictions' },
    { icon: 'M3 12a9 9 0 1 0 3-6.7M3 4v5h5m4-2v5l3 2', label: 'History', path: '/history' },
    { icon: 'M11 18a7 7 0 1 1 7-7 7 7 0 0 1-7 7Zm5-2 5 5m-10-13v3l2 2', label: 'Explainability', path: '/explainability' },
    { icon: 'M4 20V12m5 8V4m5 16v-6m5 6V9M2 20h20', label: 'Metrics', path: '/metrics' },
    { icon: 'M3 19h18M5 15l4-4 4 2 6-8M5 15v3m4-7v7m4-5v5m6-13v13', label: 'Visualization', path: '/visualization' },
    { icon: 'M12 15.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7Zm0-13 1.2 2.1 2.3.5 2.1-1 2.3 2.3-1 2.1.5 2.3L21.5 12l-2.1 1.2-.5 2.3 1 2.1-2.3 2.3-2.1-1-2.3.5L12 21.5l-1.2-2.1-2.3-.5-2.1 1-2.3-2.3 1-2.1-.5-2.3L2.5 12l2.1-1.2.5-2.3-1-2.1 2.3-2.3 2.1 1 2.3-.5L12 2.5Z', label: 'Settings', path: '/settings' }
  ]

  return (
    <aside className={`retail-sidebar sticky top-0 h-dvh w-14 shrink-0 md:w-56 xl:w-64 border-r flex flex-col ${isDarkMode ? 'retail-sidebar-dark' : ''}`}>
      {/* Logo */}
      <div className="p-2 md:px-5 md:py-6 border-b border-white/10">
        <div className="flex items-center space-x-2">
          <div className="w-9 h-9 bg-[#b9e5cf] rounded-lg flex items-center justify-center">
            <svg className="w-5 h-5 text-[#113b34]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" />
            </svg>
          </div>
          <span className="hidden md:inline text-base font-semibold tracking-tight text-white">Retail Basket</span>
        </div>
      </div>

      {/* Navigation */}
      <nav aria-label="Main navigation" className="flex-1 overflow-y-auto p-1 md:p-3 space-y-1">
        {menuItems.map((item) => (
          <button
            key={item.label}
            aria-label={item.label}
            title={item.label}
            aria-current={activeMenu === item.label ? 'page' : undefined}
            onClick={() => navigate(item.path)}
            className={`retail-nav-item w-full flex items-center justify-center md:justify-start md:space-x-3 px-1 md:px-4 py-3 rounded-lg text-sm font-medium transition ${activeMenu === item.label ? 'retail-nav-active' : ''}`}
          >
            <svg aria-hidden="true" className="w-5 h-5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d={item.icon} /></svg>
            <span className="hidden md:inline">{item.label}</span>
          </button>
        ))}
      </nav>

      {/* Logout */}
      <div className="p-1 md:p-3 border-t border-white/10">
        <button
          onClick={onLogout}
          aria-label="Log out"
          className="retail-nav-item w-full flex items-center justify-center md:justify-start md:space-x-3 px-1 md:px-4 py-3 rounded-lg text-sm font-medium transition"
        >
          <svg aria-hidden="true" className="w-5 h-5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d="M10 17l5-5-5-5m5 5H3m9-8h6a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-6" /></svg>
          <span className="hidden md:inline">Logout</span>
        </button>
      </div>
    </aside>
  )
}

export default Sidebar
