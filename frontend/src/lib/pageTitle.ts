import { useEffect } from 'react'

export const APP_NAME = 'E-Learning'

export function formatPageTitle(title: string): string {
  return title ? `${title} | ${APP_NAME}` : APP_NAME
}

export function useDocumentTitle(title: string) {
  useEffect(() => {
    document.title = formatPageTitle(title)
  }, [title])
}
