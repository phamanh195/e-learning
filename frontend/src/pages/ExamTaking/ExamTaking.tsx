import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { useNavigate, useParams } from 'react-router-dom'
import { BackButton } from '../../components/BackButton/BackButton'
import { Button } from '../../components/Button/Button'
import { ConfirmModal } from '../../components/ConfirmModal/ConfirmModal'
import { findAttemptRecordById } from '../../lib/attemptHistory'
import {
  fetchAttemptReviewDetail,
  fetchExamDetail,
  groupQuestionsByPage,
  groupQuestionsByPart,
  submitExamAttempt,
} from '../../lib/examTaking'
import type { AttemptAnswers, AttemptReviewDetail, ExamDetail, ExamQuestion, SubmitAttemptResult } from '../../lib/examTaking'
import { usePageBreadcrumb, usePageHeaderPortals } from '../../lib/pageMeta'
import styles from './ExamTaking.module.css'

type ScreenMode = 'loading' | 'prepare' | 'in-progress' | 'review'
type ConfirmKind = 'submit' | 'cancel' | null

const MIN_PREVIEW_RATIO = 0.5
const MAX_PREVIEW_RATIO = 0.8

function formatTime(totalSeconds: number): string {
  const clamped = Math.max(0, totalSeconds)
  const hours = Math.floor(clamped / 3600)
  const minutes = Math.floor((clamped % 3600) / 60)
  const seconds = clamped % 60
  const pad = (value: number) => String(value).padStart(2, '0')
  return hours > 0 ? `${pad(hours)}:${pad(minutes)}:${pad(seconds)}` : `${pad(minutes)}:${pad(seconds)}`
}

interface ExamWorkspaceProps {
  questions: ExamQuestion[]
  previewRatio: number
  onSplitterPointerDown: () => void
  disabled?: boolean
  // In Progress: user is picking answers. Review: answers are fixed and graded.
  answers: AttemptAnswers
  onSelectAnswer?: (questionId: number, optionKey: string) => void
  reviewMode?: boolean
}

function ExamWorkspace({
  questions,
  previewRatio,
  onSplitterPointerDown,
  disabled = false,
  answers,
  onSelectAnswer,
  reviewMode = false,
}: ExamWorkspaceProps) {
  const parts = useMemo(() => groupQuestionsByPart(questions), [questions])
  // All pages stay mounted in the preview pane (see below) so images are never re-fetched
  // when the user switches parts — only their visibility toggles.
  const allPages = useMemo(() => groupQuestionsByPage(questions), [questions])

  const [selectedPart, setSelectedPart] = useState(() => parts[0]?.part ?? 0)
  const activePart = parts.find((candidate) => candidate.part === selectedPart) ?? parts[0]

  const partQuestions = useMemo(
    () => (activePart ? questions.filter((question) => question.part === activePart.part) : []),
    [questions, activePart],
  )
  const partPages = useMemo(() => groupQuestionsByPage(partQuestions), [partQuestions])
  const answeredInPart = partQuestions.filter((question) => Boolean(answers[question.id])).length

  // Preview page numbers are shown relative to each part (Page 1, 2, ... within that
  // part) rather than the exam-wide page number, since that's what the user navigates by.
  const relativePageNumbers = useMemo(() => {
    const map = new Map<number, number>()
    const counters = new Map<number, number>()
    for (const page of allPages) {
      const next = (counters.get(page.part) ?? 0) + 1
      counters.set(page.part, next)
      map.set(page.page, next)
    }
    return map
  }, [allPages])

  if (!activePart) return null

  return (
    <div className={styles.workspace}>
      <div className={styles.partBar}>
        <div className={styles.partTabs}>
          {parts.map((part) => (
            <button
              key={part.part}
              type="button"
              className={[styles.partTab, part.part === activePart.part ? styles.partTabActive : ''].filter(Boolean).join(' ')}
              onClick={() => setSelectedPart(part.part)}
            >
              Part {part.part}
            </button>
          ))}
        </div>

        <div className={styles.partInfo}>
          <span className={styles.partInfoDescription}>{activePart.description}</span>
          <span className={styles.partInfoProgress}>
            {answeredInPart}/{partQuestions.length} answered
          </span>
        </div>
      </div>

      <div className={styles.body}>
        <div
          className={[styles.questionPane, disabled ? styles.blurred : ''].filter(Boolean).join(' ')}
          style={{ width: `${(1 - previewRatio) * 100}%` }}
        >
          {partPages.map((page) => {
            const pageQuestions = questions.filter((question) => page.questionIds.includes(question.id))
            const passage = pageQuestions.find((question) => question.passage)?.passage

            return (
              <div key={page.page} className={styles.questionGroup}>
                {passage && <p className={styles.passage}>{passage}</p>}

                {pageQuestions.map((question) => {
                  const selected = answers[question.id]

                  return (
                    <div key={question.id} className={styles.questionBlock}>
                      <p className={styles.questionText}>{question.question}</p>
                      <div className={styles.choices}>
                        {Object.entries(question.options).map(([key, text]) => {
                          if (reviewMode) {
                            const isCorrect = key === question.correctAnswer
                            const isUserWrong = key === selected && !isCorrect
                            const choiceClass = [
                              styles.choice,
                              isCorrect ? styles.choiceCorrect : '',
                              isUserWrong ? styles.choiceIncorrect : '',
                            ]
                              .filter(Boolean)
                              .join(' ')
                            return (
                              <div key={key} className={choiceClass}>
                                <span className={styles.choiceKey}>{key}</span>
                                <span>{text}</span>
                              </div>
                            )
                          }

                          return (
                            <label
                              key={key}
                              className={[styles.choice, selected === key ? styles.choiceSelected : '']
                                .filter(Boolean)
                                .join(' ')}
                            >
                              <input
                                type="radio"
                                name={`question-${question.id}`}
                                checked={selected === key}
                                disabled={disabled}
                                onChange={() => onSelectAnswer?.(question.id, key)}
                              />
                              <span className={styles.choiceKey}>{key}</span>
                              <span>{text}</span>
                            </label>
                          )
                        })}
                      </div>

                      {reviewMode && (
                        <div className={styles.explanation}>
                          <strong>Explanation</strong>
                          <p>{question.explaination}</p>
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            )
          })}
        </div>

        <div
          className={styles.splitter}
          onPointerDown={onSplitterPointerDown}
          role="separator"
          aria-orientation="vertical"
        />

        <div
          className={[styles.previewPane, disabled ? styles.blurred : ''].filter(Boolean).join(' ')}
          style={{ width: `${previewRatio * 100}%` }}
        >
          {allPages.map((page) => (
            <div
              key={page.page}
              className={[styles.pageBlock, page.part !== activePart.part ? styles.pageBlockHidden : '']
                .filter(Boolean)
                .join(' ')}
            >
              <span className={styles.pageLabel}>Page {relativePageNumbers.get(page.page)}</span>
              <img src={page.previewUrl} alt={`Book page ${relativePageNumbers.get(page.page)}`} className={styles.previewImage} />
            </div>
          ))}
        </div>

        {disabled && (
          <div className={styles.pauseOverlay}>
            <span>⏸ Paused — click Resume to continue</span>
          </div>
        )}
      </div>
    </div>
  )
}

export function ExamTaking() {
  const { examCode: examCodeParam, attemptId: attemptIdParam } = useParams()
  const navigate = useNavigate()

  const [mode, setMode] = useState<ScreenMode>('loading')
  const [exam, setExam] = useState<ExamDetail | null>(null)
  const [reviewData, setReviewData] = useState<AttemptReviewDetail | null>(null)
  const [answers, setAnswers] = useState<AttemptAnswers>({})
  const [remainingSeconds, setRemainingSeconds] = useState(0)
  const [isPaused, setIsPaused] = useState(false)
  const [confirmKind, setConfirmKind] = useState<ConfirmKind>(null)
  const [result, setResult] = useState<SubmitAttemptResult | null>(null)
  const [showResultModal, setShowResultModal] = useState(false)
  const [previewRatio, setPreviewRatio] = useState(0.5)
  const [submitting, setSubmitting] = useState(false)

  const bodyRef = useRef<HTMLDivElement>(null)
  const draggingRef = useRef(false)

  const isReviewEntry = Boolean(attemptIdParam)
  const { leftEl, centerEl, actionsEl } = usePageHeaderPortals()

  usePageBreadcrumb({
    title: exam ? `${exam.bookName} — ${exam.examName}` : 'Exam',
    parent: { title: isReviewEntry ? 'Attempt History' : 'Exam Library', path: isReviewEntry ? '/attempt-history' : '/exams' },
    // This screen supplies its own Back button (with confirm-modal awareness) via the
    // header left portal, so suppress AppFrame's default one to avoid a duplicate.
    hideBackButton: true,
  })

  useEffect(() => {
    let cancelled = false

    async function load() {
      if (attemptIdParam) {
        const attemptId = Number(attemptIdParam)
        const record = findAttemptRecordById(attemptId)
        const examCode = record?.examCode ?? examCodeParam
        if (!examCode) return
        const detail = await fetchAttemptReviewDetail(attemptId, examCode)
        if (cancelled) return
        setReviewData(detail)
        setAnswers(detail.answers)
        setMode('review')
        return
      }

      if (!examCodeParam) return
      const detail = await fetchExamDetail(examCodeParam)
      if (cancelled) return
      setExam(detail)
      setRemainingSeconds(detail.durationSeconds)
      setMode('prepare')
    }

    load()
    return () => {
      cancelled = true
    }
  }, [attemptIdParam, examCodeParam])

  // Countdown timer — only ticks while In Progress and not paused.
  useEffect(() => {
    if (mode !== 'in-progress' || isPaused) return

    const interval = setInterval(() => {
      setRemainingSeconds((current) => Math.max(0, current - 1))
    }, 1000)

    return () => clearInterval(interval)
  }, [mode, isPaused])

  const handleAutoSubmit = useCallback(async () => {
    if (!exam || submitting) return
    setSubmitting(true)
    const submitResult = await submitExamAttempt(exam, answers)
    setResult(submitResult)
    setShowResultModal(true)
    setSubmitting(false)
  }, [exam, answers, submitting])

  // A1 — Timeout: auto-submit as soon as the countdown reaches zero.
  useEffect(() => {
    if (mode === 'in-progress' && !isPaused && remainingSeconds === 0 && !showResultModal) {
      handleAutoSubmit()
    }
  }, [mode, isPaused, remainingSeconds, showResultModal, handleAutoSubmit])

  const completedCount = useMemo(() => Object.keys(answers).length, [answers])

  function handleStart() {
    setMode('in-progress')
  }

  function handleSelectAnswer(questionId: number, optionKey: string) {
    if (isPaused) return
    setAnswers((current) => ({ ...current, [questionId]: optionKey }))
  }

  function handlePause() {
    setIsPaused(true)
  }

  function handleResume() {
    setIsPaused(false)
  }

  function handleSubmitClick() {
    setConfirmKind('submit')
  }

  function handleCancelClick() {
    setConfirmKind('cancel')
  }

  async function handleConfirm() {
    if (confirmKind === 'submit') {
      setConfirmKind(null)
      await handleAutoSubmit()
      return
    }
    if (confirmKind === 'cancel') {
      setConfirmKind(null)
      navigate('/exams')
    }
  }

  function handleDismissConfirm() {
    setConfirmKind(null)
  }

  function handleCloseResult() {
    if (!exam || !result) return
    setShowResultModal(false)
    setReviewData({
      ...exam,
      attemptId: result.attemptId,
      answers,
      correctCount: result.correctCount,
      toeicScore: result.toeicScore,
    })
    setMode('review')
  }

  function handleBack() {
    if (mode === 'prepare') {
      navigate('/exams')
      return
    }
    if (mode === 'review') {
      navigate('/attempt-history')
      return
    }
    setConfirmKind('cancel')
  }

  function handleSplitterPointerDown() {
    draggingRef.current = true
  }

  useEffect(() => {
    function handlePointerMove(event: PointerEvent) {
      if (!draggingRef.current || !bodyRef.current) return
      const rect = bodyRef.current.getBoundingClientRect()
      const ratioFromLeft = (event.clientX - rect.left) / rect.width
      const previewFraction = 1 - ratioFromLeft
      const clamped = Math.min(MAX_PREVIEW_RATIO, Math.max(MIN_PREVIEW_RATIO, previewFraction))
      setPreviewRatio(clamped)
    }

    function handlePointerUp() {
      draggingRef.current = false
    }

    window.addEventListener('pointermove', handlePointerMove)
    window.addEventListener('pointerup', handlePointerUp)
    return () => {
      window.removeEventListener('pointermove', handlePointerMove)
      window.removeEventListener('pointerup', handlePointerUp)
    }
  }, [])

  if (mode === 'loading') {
    return <p className={styles.status}>Loading...</p>
  }

  if (mode === 'review' && reviewData) {
    return (
      <div className={styles.screen}>
        {centerEl &&
          createPortal(
            <span className={styles.counterReview}>
              Correct {reviewData.correctCount}/{reviewData.totalQuestions} · TOEIC Reading{' '}
              {reviewData.toeicScore}
            </span>,
            centerEl,
          )}
        {leftEl && createPortal(<BackButton onClick={handleBack} />, leftEl)}

        <div ref={bodyRef} className={styles.bodyWrapper}>
          <ExamWorkspace
            questions={reviewData.questions}
            previewRatio={previewRatio}
            onSplitterPointerDown={handleSplitterPointerDown}
            answers={reviewData.answers}
            reviewMode
          />
        </div>
      </div>
    )
  }

  if (!exam) return null

  if (mode === 'prepare') {
    return (
      <div className={styles.screen}>
        {centerEl && createPortal(<span className={styles.timer}>{formatTime(exam.durationSeconds)}</span>, centerEl)}
        {leftEl && createPortal(<BackButton onClick={handleBack} />, leftEl)}

        <div className={styles.prepareBody}>
          <p className={styles.prepareMeta}>
            {exam.totalQuestions} questions · {Math.round(exam.durationSeconds / 60)} minutes
          </p>
          <p className={styles.prepareInstructions}>
            Answer every question before time runs out. You can pause at any time — the timer
            stops and resumes exactly where you left off. Submitting grades any unanswered
            questions as incorrect.
          </p>
          <Button variant="primary" onClick={handleStart}>
            Start
          </Button>
        </div>
      </div>
    )
  }

  // in-progress (and paused)
  return (
    <div className={styles.screen}>
      {centerEl &&
        createPortal(
          <>
            <span className={styles.counter}>
              Completed {completedCount}/{exam.totalQuestions}
            </span>
            <span className={styles.timer}>{formatTime(remainingSeconds)}</span>
          </>,
          centerEl,
        )}
      {leftEl && createPortal(<BackButton onClick={handleBack} />, leftEl)}
      {actionsEl &&
        createPortal(
          <>
            {isPaused ? (
              <Button variant="primary" onClick={handleResume}>
                Resume
              </Button>
            ) : (
              <>
                <Button variant="secondary" onClick={handlePause}>
                  Pause
                </Button>
                <Button variant="primary" onClick={handleSubmitClick}>
                  Submit
                </Button>
              </>
            )}
            <Button variant="secondary" onClick={handleCancelClick}>
              Cancel
            </Button>
          </>,
          actionsEl,
        )}

      <div ref={bodyRef} className={styles.bodyWrapper}>
        <ExamWorkspace
          questions={exam.questions}
          previewRatio={previewRatio}
          onSplitterPointerDown={handleSplitterPointerDown}
          disabled={isPaused}
          answers={answers}
          onSelectAnswer={handleSelectAnswer}
        />
      </div>

      {confirmKind === 'submit' && (
        <ConfirmModal
          title="Submit exam?"
          message="Submitting ends this attempt and grades your current answers. Unanswered questions are graded as incorrect."
          confirmLabel="Submit"
          onConfirm={handleConfirm}
          onDismiss={handleDismissConfirm}
        />
      )}

      {confirmKind === 'cancel' && (
        <ConfirmModal
          title="Cancel exam?"
          message="Leaving now discards this attempt. Your answers will not be saved."
          confirmLabel="Discard"
          onConfirm={handleConfirm}
          onDismiss={handleDismissConfirm}
        />
      )}

      {showResultModal && result && (
        <div className={styles.resultOverlay}>
          <div className={styles.resultModal}>
            <h2 className={styles.resultTitle}>Exam Result</h2>
            <p className={styles.resultScore}>
              Score: {result.correctCount} / {result.totalQuestions} (
              {Math.round((result.correctCount / result.totalQuestions) * 100)}%)
            </p>
            <p className={styles.resultToeic}>TOEIC Reading: {result.toeicScore}</p>
            <Button variant="primary" onClick={handleCloseResult}>
              Close
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}
