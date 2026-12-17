import { useEffect, useState } from 'react'
import './App.css'

const REMEMBERED_EMAIL_KEY = 'nexus-remembered-email'
const PROTOTYPE_SESSION_KEY = 'nexus-prototype-authenticated'
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const DASHBOARD_SRC = '/nexus_dashboard%20(2).html'
const DASHBOARD_TITLE = 'NEXUS — AI Agent Control Tower | Dashboard'
const LAUNCH_AGENT_DEFINITIONS = [
  { name: 'Requirement Analysis', icon: 'manage_search', accent: 'var(--brand-indigo)' },
  { name: 'Project Planning', icon: 'calendar_month', accent: 'var(--brand-purple)' },
  { name: 'Architecture Design', icon: 'account_tree', accent: 'var(--brand-sky)' },
  { name: 'UI/UX Design', icon: 'design_services', accent: 'var(--light-primary)' },
  { name: 'Coding', icon: 'code', accent: 'var(--brand-indigo)' },
  { name: 'Code Review', icon: 'fact_check', accent: 'var(--brand-purple)' },
  { name: 'Testing', icon: 'science', accent: 'var(--brand-sky)' },
  { name: 'Security', icon: 'shield', accent: 'var(--light-primary)' },
  { name: 'Deployment', icon: 'cloud_upload', accent: 'var(--brand-indigo)' },
  { name: 'Monitoring & Maintenance', icon: 'monitoring', accent: 'var(--brand-purple)' },
]
const LAUNCH_AGENTS = LAUNCH_AGENT_DEFINITIONS.map((agent, index) => {
  const angle = (-90 + index * 36) * (Math.PI / 180)
  return {
    ...agent,
    x: 50 + 39 * Math.cos(angle),
    y: 50 + 39 * Math.sin(angle),
    mobileX: index % 2 === 0 ? 18 : 82,
    mobileY: 10 + Math.floor(index / 2) * 20,
  }
})

function readStoredValue(storageName, key) {
  try {
    return window[storageName].getItem(key)
  } catch (storageError) {
    console.error(`Unable to read ${storageName} value "${key}".`, storageError)
    return null
  }
}

function hasPrototypeSession() {
  return readStoredValue('localStorage', PROTOTYPE_SESSION_KEY) === 'true'
    || readStoredValue('sessionStorage', PROTOTYPE_SESSION_KEY) === 'true'
}

function persistPrototypeSession(email, rememberMe) {
  try {
    sessionStorage.setItem(PROTOTYPE_SESSION_KEY, 'true')
    if (rememberMe) {
      localStorage.setItem(REMEMBERED_EMAIL_KEY, email)
      localStorage.setItem(PROTOTYPE_SESSION_KEY, 'true')
    } else {
      localStorage.removeItem(REMEMBERED_EMAIL_KEY)
      localStorage.removeItem(PROTOTYPE_SESSION_KEY)
    }
  } catch (storageError) {
    console.error('Unable to persist the frontend prototype session.', storageError)
  }
}

function NexusMark({ small = false }) {
  return (
    <span className={`nexus-mark${small ? ' nexus-mark--small' : ''}`} aria-hidden="true">
      <span className="material-symbols-outlined">hub</span>
    </span>
  )
}

function Brand({ compact = false }) {
  return (
    <div className={`brand${compact ? ' brand--compact' : ''}`}>
      <NexusMark small={compact} />
      <span className="brand__name">NEXUS</span>
      {!compact && <span className="brand__edition">AI Control Tower</span>}
    </div>
  )
}

function LaunchScreen({ isLeaving }) {
  return (
    <main className={`launch-screen${isLeaving ? ' launch-screen--leaving' : ''}`} aria-label="NEXUS loading">
      <div className="launch-ambient launch-ambient--one" aria-hidden="true" />
      <div className="launch-ambient launch-ambient--two" aria-hidden="true" />
      <header className="launch-header">
        <Brand compact />
        <span className="launch-header__descriptor">AI AGENT NETWORK</span>
      </header>
      <section className="launch-content" aria-label="NEXUS multi-agent orchestration">
        <div className="launch-stage" role="img" aria-label="NEXUS intelligence hub connected to ten AI agents">
          <svg className="launch-connections" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
            <defs>
              <linearGradient id="launch-link-gradient" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0" stopColor="#6366F1" stopOpacity="0.62" />
                <stop offset="1" stopColor="#8B5CF6" stopOpacity="0.32" />
              </linearGradient>
            </defs>
            <g className="launch-connections__desktop">
              {LAUNCH_AGENTS.map((agent, index) => (
                <line
                  key={`desktop-link-${agent.name}`}
                  className="launch-link"
                  pathLength="1"
                  style={{ animationDelay: `${1.2 + index * 0.29}s` }}
                  x1="50"
                  x2={agent.x}
                  y1="50"
                  y2={agent.y}
                />
              ))}
            </g>
            <g className="launch-connections__mobile">
              {LAUNCH_AGENTS.map((agent, index) => (
                <line
                  key={`mobile-link-${agent.name}`}
                  className="launch-link"
                  pathLength="1"
                  style={{ animationDelay: `${1.2 + index * 0.29}s` }}
                  x1="50"
                  x2={agent.mobileX}
                  y1="50"
                  y2={agent.mobileY}
                />
              ))}
            </g>
          </svg>
          <div className="launch-core-orbits" aria-hidden="true">
            <span className="launch-core-orbit launch-core-orbit--outer" />
            <span className="launch-core-orbit launch-core-orbit--middle" />
            <span className="launch-core-orbit launch-core-orbit--inner" />
          </div>
          <div className="launch-hub">
            <NexusMark />
          </div>
          {LAUNCH_AGENTS.map((agent, index) => (
            <div
              className="launch-agent"
              key={agent.name}
              style={{
                '--agent-accent': agent.accent,
                '--agent-x': `${agent.x}%`,
                '--agent-y': `${agent.y}%`,
                '--agent-mobile-x': `${agent.mobileX}%`,
                '--agent-mobile-y': `${agent.mobileY}%`,
                animationDelay: `${1.2 + index * 0.29}s`,
              }}
            >
              <span className="launch-agent__icon material-symbols-outlined" aria-hidden="true">{agent.icon}</span>
              <span className="launch-agent__name">{agent.name}</span>
            </div>
          ))}
        </div>
        <h1 className="launch-product-title">
          <span>NEXUS:</span> <span>Multi-Agent Control Tower</span>
        </h1>
      </section>
      <footer className="launch-footer">
        <div className="launch-loader" role="status" aria-label="Loading">
          <span />
          <span />
          <span />
          <span />
          <span />
          <span />
          <span />
          <span />
          <span />
          <span />
          <span />
          <span />
        </div>
        <p className="launch-status">INITIALIZING AI AGENT NETWORK...</p>
      </footer>
    </main>
  )
}

function LoginScreen({ onLogin }) {
  const [email, setEmail] = useState(() => readStoredValue('localStorage', REMEMBERED_EMAIL_KEY) || '')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [rememberMe, setRememberMe] = useState(() => Boolean(readStoredValue('localStorage', REMEMBERED_EMAIL_KEY)))
  const [emailTouched, setEmailTouched] = useState(false)
  const [error, setError] = useState('')
  const [showResetHelp, setShowResetHelp] = useState(false)
  const [googleMessage, setGoogleMessage] = useState('')
  const validEmail = EMAIL_PATTERN.test(email.trim())
  const showEmailError = emailTouched && email.trim() && !validEmail

  function handleSubmit(event) {
    event.preventDefault()
    if (!email.trim() || !password) {
      setError('Enter both your email and password to continue.')
      return
    }

    if (!validEmail) {
      setEmailTouched(true)
      setError('')
      return
    }

    persistPrototypeSession(email.trim(), rememberMe)
    setError('')
    onLogin()
  }

  return (
    <main className="auth-screen">
      <section className="login-brand-panel">
        <header className="login-brand-header">
          <Brand />
        </header>
        <div className="login-content">
          <section className="login-card" aria-labelledby="login-title">
            <p className="login-card__eyebrow">Welcome Back</p>
            <h1 id="login-title">Sign in to NEXUS</h1>
            <p className="login-card__subtitle">Your intelligent command center awaits.</p>

            <form onSubmit={handleSubmit} noValidate>
              <label className="form-label" htmlFor="email">Email address</label>
              <div className={`input-wrap${showEmailError ? ' input-wrap--invalid' : ''}`}>
                <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="5" width="17" height="14" rx="3" /><path d="m4.5 7 7.5 6 7.5-6" /></svg>
                <input
                  autoComplete="email"
                  id="email"
                  inputMode="email"
                  name="email"
                  onBlur={() => setEmailTouched(true)}
                  onChange={(event) => { setEmail(event.target.value); setError('') }}
                  placeholder="you@company.com"
                  required
                  type="email"
                  value={email}
                  aria-invalid={Boolean(showEmailError)}
                  aria-describedby={showEmailError ? 'email-error' : undefined}
                />
              </div>
              {showEmailError && <p className="field-error" id="email-error" role="alert">Enter a valid email address.</p>}

              <div className="form-label-row">
                <label className="form-label" htmlFor="password">Password</label>
                <button className="text-button" onClick={() => setShowResetHelp(!showResetHelp)} type="button">Forgot password?</button>
              </div>
              <div className="input-wrap">
                <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4.5" y="10" width="15" height="10" rx="2.5" /><path d="M8 10V7a4 4 0 0 1 8 0v3m-4 4v2" /></svg>
                <input
                  autoComplete="current-password"
                  id="password"
                  name="password"
                  onChange={(event) => { setPassword(event.target.value); setError('') }}
                  placeholder="Enter your password"
                  required
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                />
                <button
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  aria-pressed={showPassword}
                  className="password-toggle"
                  onClick={() => setShowPassword(!showPassword)}
                  type="button"
                >
                  {showPassword ? 'Hide' : 'Show'}
                </button>
              </div>

              {showResetHelp && (
                <p className="form-note" role="status">Password recovery isn’t available in this demo.</p>
              )}
              {error && <p className="form-error" role="alert">{error}</p>}

              <div className="login-options">
                <label className="remember-option">
                  <input checked={rememberMe} onChange={(event) => setRememberMe(event.target.checked)} type="checkbox" />
                  <span className="remember-option__check" aria-hidden="true" />
                  Remember me
                </label>
              </div>

              {email.trim() && password && (
                <button className="login-submit" disabled={!validEmail} type="submit">
                  <span>Sign In</span>
                  <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 10h12m-5-5 5 5-5 5" /></svg>
                </button>
              )}
            </form>

            <div className="login-separator"><span>OR CONTINUE WITH</span></div>
            <button className="google-login" onClick={() => setGoogleMessage('Google sign-in is not configured yet.')} type="button">
              <svg viewBox="0 0 48 48" aria-hidden="true">
                <path fill="#4285F4" d="M43.6 20.1H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 8 3l5.7-5.7C34 6.1 29.3 4 24 4 13 4 4 13 4 24s9 20 20 20 20-9 20-20c0-1.3-.1-2.6-.4-3.9z" />
                <path fill="#34A853" d="M6.3 14.7 13 19.5C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 8 3l5.7-5.7C34 6.1 29.3 4 24 4c-7.6 0-14.2 4.3-17.7 10.7z" />
                <path fill="#FBBC05" d="M24 44c5.2 0 9.5-1.7 12.7-4.6l-6-4.6C29.1 36.2 26.7 37 24 37c-5.2 0-9.6-3.5-11.1-8.2l-6.7 5.2C9.7 40 16.3 44 24 44z" />
                <path fill="#EA4335" d="M12.9 28.8c-.4-1.2-.7-2.5-.7-3.8s.3-2.6.7-3.8l-6.7-5.2C4.8 18.5 4 21.2 4 25s.8 6.5 2.2 9l6.7-5.2z" />
              </svg>
              <span>Continue with Google</span>
            </button>
            {googleMessage && <p className="form-note google-message" role="status">{googleMessage}</p>}
            <p className="login-card__disclaimer">Frontend prototype only — this sign-in is not secure authentication.</p>
          </section>
        </div>
      </section>
      <aside className="login-art-panel" aria-label="Abstract blue, lavender, and pink fluid artwork">
        <svg className="login-artwork" viewBox="0 0 800 1000" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
          <defs>
            <linearGradient id="art-base" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stopColor="#DBEAFE" />
              <stop offset="0.48" stopColor="#EDE9FE" />
              <stop offset="1" stopColor="#FCE7F3" />
            </linearGradient>
            <linearGradient id="art-flow-one" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stopColor="#60A5FA" stopOpacity="0.8" />
              <stop offset="0.52" stopColor="#A78BFA" stopOpacity="0.68" />
              <stop offset="1" stopColor="#F9A8D4" stopOpacity="0.72" />
            </linearGradient>
            <linearGradient id="art-flow-two" x1="1" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#C4B5FD" stopOpacity="0.84" />
              <stop offset="1" stopColor="#93C5FD" stopOpacity="0.52" />
            </linearGradient>
            <filter id="art-soften" x="-30%" y="-30%" width="160%" height="160%">
              <feGaussianBlur stdDeviation="30" />
            </filter>
          </defs>
          <rect width="800" height="1000" fill="url(#art-base)" />
          <path d="M-120 210C40 20 210 86 322 224c117 143 175 190 326 130 106-42 173-12 218 62v372c-147 104-247 46-377-31-159-94-233-120-359-37-100 66-188 39-250-22z" fill="url(#art-flow-one)" filter="url(#art-soften)" />
          <path d="M-40 680c154-178 294-199 422-94 114 94 204 107 320 37 81-49 151-58 218-29v348H-40z" fill="url(#art-flow-two)" opacity="0.76" />
          <path d="M-70 381c151-127 281-94 407 27 133 127 233 137 365 44 75-53 138-66 207-37" fill="none" stroke="#FFFFFF" strokeOpacity="0.72" strokeWidth="3" />
          <path d="M-40 443c139-112 260-78 383 39 132 124 237 128 369 34 71-50 132-63 197-38" fill="none" stroke="#FFFFFF" strokeOpacity="0.44" strokeWidth="1.5" />
          <circle cx="605" cy="228" r="118" fill="#FFFFFF" fillOpacity="0.22" filter="url(#art-soften)" />
        </svg>
        <div className="login-art-showcase">
          <div className="network-display" aria-hidden="true">
            <svg className="network-display__connections" viewBox="0 0 360 360">
              <path d="M180 180 180 24M180 180 336 180M180 180 180 336M180 180 24 180" />
              <path d="M180 180 70 70M180 180 290 70M180 180 290 290M180 180 70 290" />
            </svg>
            <div className="network-display__ring network-display__ring--outer" />
            <div className="network-display__ring network-display__ring--middle" />
            <div className="network-display__ring network-display__ring--inner" />
            <div className="network-display__agent-orbit">
              <span className="network-display__node network-display__node--top" />
              <span className="network-display__node network-display__node--right" />
              <span className="network-display__node network-display__node--bottom" />
              <span className="network-display__node network-display__node--left" />
            </div>
            <div className="network-display__hub"><NexusMark /></div>
          </div>
          <div className="login-art-copy">
            <h2>One Intelligence.<br />Multiple Agents.<br />Infinite Possibilities.</h2>
            <p>Orchestrating the future of autonomous enterprise workflows.</p>
            <span className="login-art-copy__accent" />
          </div>
        </div>
      </aside>
    </main>
  )
}

function App() {
  const [screen, setScreen] = useState('launch')
  const [launchLeaving, setLaunchLeaving] = useState(false)
  const [dashboardLoadError, setDashboardLoadError] = useState(false)
  const [dashboardAttempt, setDashboardAttempt] = useState(0)

  function handleLogin() {
    setDashboardLoadError(false)
    setScreen('dashboard')
  }

  function handleDashboardLoad(event) {
    if (event.currentTarget.contentDocument?.title !== DASHBOARD_TITLE) {
      setDashboardLoadError(true)
    }
  }

  useEffect(() => {
    const exitTimer = window.setTimeout(() => setLaunchLeaving(true), 6000)
    const loginTimer = window.setTimeout(() => {
      setScreen(hasPrototypeSession() ? 'dashboard' : 'login')
    }, 6450)

    return () => {
      window.clearTimeout(exitTimer)
      window.clearTimeout(loginTimer)
    }
  }, [])

  if (screen === 'launch') return <LaunchScreen isLeaving={launchLeaving} />
  if (screen === 'login') return <LoginScreen onLogin={handleLogin} />

  if (dashboardLoadError) {
    return (
      <main className="dashboard-load-error" role="alert">
        <h1>NEXUS dashboard could not be loaded</h1>
        <p>Check that the dashboard file is available, then try again.</p>
        <button
          onClick={() => {
            setDashboardLoadError(false)
            setDashboardAttempt((attempt) => attempt + 1)
          }}
          type="button"
        >
          Retry dashboard
        </button>
      </main>
    )
  }

  return (
    <iframe
      className="dashboard-frame"
      key={dashboardAttempt}
      onError={() => setDashboardLoadError(true)}
      onLoad={handleDashboardLoad}
      src={DASHBOARD_SRC}
      title="NEXUS AI Agent Control Tower"
    />
  )
}

export default App
