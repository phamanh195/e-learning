import type { ReactNode } from 'react'
import { Button } from '../Button/Button'
import styles from './ConfirmModal.module.css'

export interface ConfirmModalProps {
  title: string
  message: ReactNode
  confirmLabel?: string
  dismissLabel?: string
  onConfirm: () => void
  onDismiss: () => void
}

export function ConfirmModal({
  title,
  message,
  confirmLabel = 'Confirm',
  dismissLabel = 'Cancel',
  onConfirm,
  onDismiss,
}: ConfirmModalProps) {
  return (
    <div className={styles.overlay} role="presentation" onClick={onDismiss}>
      <div
        className={styles.modal}
        role="dialog"
        aria-modal="true"
        aria-label={title}
        onClick={(event) => event.stopPropagation()}
      >
        <h2 className={styles.title}>{title}</h2>
        <p className={styles.message}>{message}</p>
        <div className={styles.actions}>
          <Button variant="secondary" onClick={onDismiss}>
            {dismissLabel}
          </Button>
          <Button variant="primary" onClick={onConfirm}>
            {confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  )
}
