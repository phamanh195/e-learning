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
      <path
        d="M3 3.75C3 3.33579 3.33579 3 3.75 3H9V15H3.75C3.33579 15 3 14.6642 3 14.25V3.75Z"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
      <path
        d="M9 3H14.25C14.6642 3 15 3.33579 15 3.75V14.25C15 14.6642 14.6642 15 14.25 15H9"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
      <path d="M5.5 6H6.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
      <path d="M5.5 8.5H6.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  )
}

function AttemptHistoryIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path
        d="M9 15.5C12.5899 15.5 15.5 12.5899 15.5 9C15.5 5.41015 12.5899 2.5 9 2.5C5.41015 2.5 2.5 5.41015 2.5 9C2.5 10.5768 3.06174 12.0222 3.99479 13.1487"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
      />
      <path d="M9 5.5V9L11.5 10.75" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M2 11L3.8 13.3L2.5 15.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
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
                Logout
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
