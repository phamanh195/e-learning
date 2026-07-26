import { useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { BackButton } from '../BackButton/BackButton'
import { getUsername, logout } from '../../lib/auth'
import { PageMetaProvider, usePageMetaContext } from '../../lib/pageMeta'
import { formatPageTitle, useDocumentTitle } from '../../lib/pageTitle'
import styles from './AppFrame.module.css'

function ExamLibraryIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M9 5.25v10.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
      <path
        d="M2.25 13.5a0.75 0.75 0 0 1-0.75-0.75V3a0.75 0.75 0 0 1 0.75-0.75h3.75a3 3 0 0 1 3 3 3 3 0 0 1 3-3h3.75a0.75 0.75 0 0 1 0.75 0.75v9.75a0.75 0.75 0 0 1-0.75 0.75h-4.5a2.25 2.25 0 0 0-2.25 2.25 2.25 2.25 0 0 0-2.25-2.25z"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function AttemptHistoryIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path
        d="M2.25 9a6.75 6.75 0 1 0 6.75-6.75 7.3125 7.3125 0 0 0-5.055 2.055L2.25 6"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path d="M2.25 2.25v3.75h3.75" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M9 5.25v3.75l3 1.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

function LogoutIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path
        d="M7 15.5H3.75C3.33579 15.5 3 15.1642 3 14.75V3.25C3 2.83579 3.33579 2.5 3.75 2.5H7"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path d="M11.5 12.5L15 9L11.5 5.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M15 9H7" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

const NAV_ITEMS = [
  { label: 'Exam Library', path: '/exams', icon: ExamLibraryIcon },
  { label: 'Attempt History', path: '/attempt-history', icon: AttemptHistoryIcon },
]

function AppFrameContent() {
  const [collapsed, setCollapsed] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)
  const navigate = useNavigate()
  const { breadcrumb, setLeftEl, setCenterEl, setActionsEl } = usePageMetaContext()
  useDocumentTitle(breadcrumb.title)

  const displayName = getUsername() ?? 'Account'
  const initial = displayName.charAt(0).toUpperCase()

  async function handleLogout() {
    setMenuOpen(false)
    await logout()
    navigate('/login')
  }

  return (
    <div className={styles.frame}>
      <nav className={`${styles.nav} ${collapsed ? styles.navCollapsed : ''}`}>
        <button
          type="button"
          className={styles.toggle}
          onClick={() => setCollapsed((current) => !current)}
          aria-label={collapsed ? 'Expand navigation' : 'Collapse navigation'}
        >
          {collapsed ? '»' : '«'}
        </button>

        <div className={styles.navItems}>
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                [styles.navItem, isActive ? styles.navItemActive : ''].filter(Boolean).join(' ')
              }
              title={item.label}
            >
              <span className={styles.navItemIcon}>
                <item.icon />
              </span>
              <span className={styles.navItemLabel}>{item.label}</span>
            </NavLink>
          ))}
        </div>

        <div className={styles.userBlock}>
          <button
            type="button"
            className={styles.userButton}
            onClick={() => setMenuOpen((current) => !current)}
          >
            <span className={styles.avatar}>{initial}</span>
            <span className={styles.userName}>{displayName}</span>
          </button>

          {menuOpen && (
            <div className={styles.userMenu}>
              <button type="button" className={styles.logoutButton} onClick={handleLogout}>
                <span className={styles.logoutIcon}>
                  <LogoutIcon />
                </span>
                <span className={styles.logoutLabel}>Logout</span>
              </button>
            </div>
          )}
        </div>
      </nav>

      <div className={styles.main}>
        <header className={styles.header}>
          <div className={styles.headerLeft}>
            <div ref={setLeftEl} className={styles.headerLeftSlot} />
            {breadcrumb.parent && !breadcrumb.hideBackButton && (
              <BackButton onClick={() => navigate(breadcrumb.parent!.path)} />
            )}
            <div className={styles.pagePath}>
              {breadcrumb.parent && (
                <>
                  <NavLink to={breadcrumb.parent.path} className={styles.pagePathLink}>
                    {breadcrumb.parent.title}
                  </NavLink>
                  <span className={styles.pagePathSeparator}>›</span>
                </>
              )}
              <span>{formatPageTitle(breadcrumb.title)}</span>
            </div>
          </div>

          <div ref={setCenterEl} className={styles.headerCenter} />

          <div className={styles.headerRight}>
            <div ref={setActionsEl} className={styles.headerActionsSlot} />
          </div>
        </header>

        <div className={styles.content}>
          <Outlet />
        </div>
      </div>
    </div>
  )
}

export function AppFrame() {
  return (
    <PageMetaProvider>
      <AppFrameContent />
    </PageMetaProvider>
  )
}
