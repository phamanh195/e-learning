import styles from './BackButton.module.css'

export interface BackButtonProps {
  onClick: () => void
}

// Compact icon-only back control shared by AppFrame's default chrome back button and
// screens (e.g. Exam Taking) that supply their own via the header's left portal slot —
// keeps size/position identical everywhere it appears so the header doesn't jump between screens.
export function BackButton({ onClick }: BackButtonProps) {
  return (
    <button type="button" className={styles.backButton} onClick={onClick} aria-label="Back">
      <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path
          d="M9.5 3.5L5 8l4.5 4.5"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </button>
  )
}
