import { createContext, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'

export interface PageBreadcrumb {
  title: string
  parent?: { title: string; path: string }
  // Pages that inject their own back button into the header's left slot (see
  // usePageHeaderPortals) set this so AppFrame doesn't also render its default Back button.
  hideBackButton?: boolean
}

interface PageMetaContextValue {
  breadcrumb: PageBreadcrumb
  setBreadcrumb: (breadcrumb: PageBreadcrumb) => void
  leftEl: HTMLDivElement | null
  setLeftEl: (el: HTMLDivElement | null) => void
  centerEl: HTMLDivElement | null
  setCenterEl: (el: HTMLDivElement | null) => void
  actionsEl: HTMLDivElement | null
  setActionsEl: (el: HTMLDivElement | null) => void
}

const PageMetaContext = createContext<PageMetaContextValue | null>(null)

export function PageMetaProvider({ children }: { children: ReactNode }) {
  const [breadcrumb, setBreadcrumb] = useState<PageBreadcrumb>({ title: '' })
  const [leftEl, setLeftEl] = useState<HTMLDivElement | null>(null)
  const [centerEl, setCenterEl] = useState<HTMLDivElement | null>(null)
  const [actionsEl, setActionsEl] = useState<HTMLDivElement | null>(null)

  return (
    <PageMetaContext.Provider
      value={{ breadcrumb, setBreadcrumb, leftEl, setLeftEl, centerEl, setCenterEl, actionsEl, setActionsEl }}
    >
      {children}
    </PageMetaContext.Provider>
  )
}

export function usePageMetaContext(): PageMetaContextValue {
  const context = useContext(PageMetaContext)
  if (!context) {
    throw new Error('usePageMetaContext must be used within a PageMetaProvider')
  }
  return context
}

export function usePageBreadcrumb(breadcrumb: PageBreadcrumb) {
  const { setBreadcrumb } = usePageMetaContext()
  const title = breadcrumb.title
  const parentTitle = breadcrumb.parent?.title
  const parentPath = breadcrumb.parent?.path
  const hideBackButton = breadcrumb.hideBackButton

  useEffect(() => {
    setBreadcrumb({
      title,
      parent: parentTitle && parentPath ? { title: parentTitle, path: parentPath } : undefined,
      hideBackButton,
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [title, parentTitle, parentPath, hideBackButton])
}

// Lets a page render content into the header's left (custom back button), center (perf/timer
// info), and right (page-specific actions) slots, which live in AppFrame. Uses portal target
// DOM nodes (rather than passing ReactNode through context state) so per-second content like a
// countdown timer doesn't churn context state on every tick.
export function usePageHeaderPortals(): {
  leftEl: HTMLDivElement | null
  centerEl: HTMLDivElement | null
  actionsEl: HTMLDivElement | null
} {
  const { leftEl, centerEl, actionsEl } = usePageMetaContext()
  return { leftEl, centerEl, actionsEl }
}
