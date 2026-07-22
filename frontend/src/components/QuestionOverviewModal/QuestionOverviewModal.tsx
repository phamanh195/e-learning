import { useEffect } from 'react'
import type { AttemptAnswers, ExamQuestion } from '../../lib/examTaking'
import styles from './QuestionOverviewModal.module.css'

export interface QuestionOverviewModalProps {
  title: string
  questions: ExamQuestion[]
  answers: AttemptAnswers
  reviewMode?: boolean
  onClose: () => void
  onJumpToQuestion: (questionId: number) => void
}

export function QuestionOverviewModal({
  title,
  questions,
  answers,
  reviewMode = false,
  onClose,
  onJumpToQuestion,
}: QuestionOverviewModalProps) {
  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [onClose])

  return (
    <div className={styles.overlay} role="presentation" onClick={onClose}>
      <div
        className={styles.modal}
        role="dialog"
        aria-modal="true"
        aria-label={title}
        onClick={(event) => event.stopPropagation()}
      >
        <div className={styles.header}>
          <h2 className={styles.title}>{title}</h2>
          <button type="button" className={styles.closeButton} onClick={onClose} aria-label="Close">
            ×
          </button>
        </div>

        <div className={styles.legend}>
          {reviewMode ? (
            <>
              <span className={styles.legendItem}>
                <span className={[styles.dot, styles.dotCorrect].join(' ')} /> Correct
              </span>
              <span className={styles.legendItem}>
                <span className={[styles.dot, styles.dotIncorrect].join(' ')} /> Incorrect
              </span>
            </>
          ) : (
            <>
              <span className={styles.legendItem}>
                <span className={[styles.dot, styles.dotFilled].join(' ')} /> Answered
              </span>
              <span className={styles.legendItem}>
                <span className={[styles.dot, styles.dotEmpty].join(' ')} /> Unanswered
              </span>
            </>
          )}
        </div>

        <p className={styles.hint}>Click a question to jump to it. Press Q or Esc to close.</p>

        <div className={styles.grid}>
          {questions.map((question) => {
            const selected = answers[question.id]
            const stateClass = reviewMode
              ? selected === question.correctAnswer
                ? styles.cellCorrect
                : styles.cellIncorrect
              : selected
                ? styles.cellFilled
                : styles.cellEmpty

            return (
              <button
                key={question.id}
                type="button"
                className={[styles.cell, stateClass].join(' ')}
                onClick={() => onJumpToQuestion(question.id)}
              >
                {question.id}
              </button>
            )
          })}
        </div>
      </div>
    </div>
  )
}
