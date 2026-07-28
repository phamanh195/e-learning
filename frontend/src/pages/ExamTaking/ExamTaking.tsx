import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { CSSProperties } from 'react'
import { createPortal } from 'react-dom'
import { useNavigate, useParams } from 'react-router-dom'
import { BackButton } from '../../components/BackButton/BackButton'
import { Button } from '../../components/Button/Button'
import { ConfirmModal } from '../../components/ConfirmModal/ConfirmModal'
import { QuestionOverviewModal } from '../../components/QuestionOverviewModal/QuestionOverviewModal'
import {
  fetchAttemptReviewDetail,
  fetchExamDetail,
  groupQuestionsByPage,
  groupQuestionsByPart,
  submitExamAttempt,
} from '../../lib/examTaking'
import type { AttemptAnswers, AttemptReviewDetail, ExamDetail, ExamParagraph, ExamQuestion, SubmitAttemptResult } from '../../lib/examTaking'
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
  paragraphs: ExamParagraph[]
  previewRatio: number
  onSplitterPointerDown: () => void
  disabled?: boolean
  onResume?: () => void
  // In Progress: user is picking answers. Review: answers are fixed and graded.
  answers: AttemptAnswers
  onSelectAnswer?: (questionId: number, optionKey: string) => void
  reviewMode?: boolean
}

function ExamWorkspace({
  questions,
  paragraphs,
  previewRatio,
  onSplitterPointerDown,
  disabled = false,
  onResume,
  answers,
  onSelectAnswer,
  reviewMode = false,
}: ExamWorkspaceProps) {
  const paragraphsByKey = useMemo(() => {
    const map = new Map<string, ExamParagraph>()
    for (const paragraph of paragraphs) {
      map.set(`${paragraph.part}-${paragraph.paragraphId}`, paragraph)
    }
    return map
  }, [paragraphs])

  const parts = useMemo(() => groupQuestionsByPart(questions), [questions])
  // All pages stay mounted in the preview pane (see below) so images are never re-fetched
  // when the user switches parts — only their visibility toggles.
  const allPages = useMemo(() => groupQuestionsByPage(questions), [questions])

  const [selectedPart, setSelectedPart] = useState(() => parts[0]?.part ?? 0)
  const [showOverview, setShowOverview] = useState(false)
  const activePart = parts.find((candidate) => candidate.part === selectedPart) ?? parts[0]

  const partQuestions = useMemo(
    () => (activePart ? questions.filter((question) => question.part === activePart.part) : []),
    [questions, activePart],
  )
  const partPages = useMemo(() => groupQuestionsByPage(partQuestions), [partQuestions])
  const answeredInPart = partQuestions.filter((question) => Boolean(answers[question.id])).length
  const correctInPart = partQuestions.filter((question) => answers[question.id] === question.correctAnswer).length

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

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key.toLowerCase() !== 'q' || event.ctrlKey || event.metaKey || event.altKey) return
      const target = event.target as HTMLElement | null
      const isTextEntry =
        target?.tagName === 'TEXTAREA' ||
        target?.isContentEditable ||
        (target?.tagName === 'INPUT' && (target as HTMLInputElement).type !== 'radio')
      if (isTextEntry) return
      setShowOverview((current) => !current)
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [])

  function handleJumpToQuestion(questionId: number) {
    setShowOverview(false)
    const element = document.getElementById(`question-${questionId}`)
    if (!element) return
    element.scrollIntoView({ behavior: 'smooth', block: 'center' })
    element.classList.add(styles.questionHighlight)
    window.setTimeout(() => element.classList.remove(styles.questionHighlight), 1500)
  }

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
          <button
            type="button"
            className={styles.partInfoProgress}
            onClick={() => setShowOverview(true)}
            title="Toggle question overview (shortcut: Q)"
          >
            {reviewMode ? correctInPart : answeredInPart}/{partQuestions.length} {reviewMode ? 'correct' : 'answered'}
          </button>
        </div>
      </div>

      <div className={styles.body}>
        <div
          className={[styles.questionPane, disabled ? styles.blurred : ''].filter(Boolean).join(' ')}
          style={{ width: `${(1 - previewRatio) * 100}%` }}
        >
          {partPages.map((page) => {
            const pageQuestions = questions.filter((question) => page.questionIds.includes(question.id))
            const paragraphQuestion = pageQuestions.find((question) => question.paragraphId !== null)
            const passage = paragraphQuestion
              ? paragraphsByKey.get(`${paragraphQuestion.part}-${paragraphQuestion.paragraphId}`)?.paragraph
              : undefined

            return (
              <div key={page.page} className={styles.questionGroup}>
                {passage && <p className={styles.passage}>{passage}</p>}

                {pageQuestions.map((question) => {
                  const selected = answers[question.id]

                  return (
                    <div key={question.id} id={`question-${question.id}`} className={styles.questionBlock}>
                      <p className={styles.questionText}>
                        <span className={styles.questionId}>{question.id}.</span> {question.question}
                      </p>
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
            <div className={styles.pauseCard}>
              <span className={styles.pauseIcon}>⏸</span>
              <h2 className={styles.pauseTitle}>Exam Paused</h2>
              <p className={styles.pauseSubtitle}>Your timer is stopped. Resume when you're ready to continue.</p>
              {onResume && (
                <Button variant="primary" onClick={onResume}>
                  Resume
                </Button>
              )}
            </div>
          </div>
        )}
      </div>

      {showOverview && (
        <QuestionOverviewModal
          title={`Part ${activePart.part} — ${activePart.name}`}
          questions={partQuestions}
          answers={answers}
          reviewMode={reviewMode}
          onClose={() => setShowOverview(false)}
          onJumpToQuestion={handleJumpToQuestion}
        />
      )}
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
  const attemptedAtRef = useRef<Date | null>(null)

  const isReviewEntry = Boolean(attemptIdParam)
  const { leftEl, centerEl, actionsEl } = usePageHeaderPortals()

  const examMeta = exam ?? reviewData

  usePageBreadcrumb({
    title: examMeta ? `${examMeta.bookName} — ${examMeta.examName}` : 'Exam',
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
        const detail = await fetchAttemptReviewDetail(attemptId)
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
    const attemptedAt = attemptedAtRef.current ?? new Date()
    const submitResult = await submitExamAttempt(exam, answers, attemptedAt, new Date())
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
    attemptedAtRef.current = new Date()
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

  function handleViewResultDetail() {
    if (!result) return
    setShowResultModal(false)
    navigate(`/attempts/${result.attemptId}`)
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
            paragraphs={reviewData.paragraphs}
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
          paragraphs={exam.paragraphs}
          previewRatio={previewRatio}
          onSplitterPointerDown={handleSplitterPointerDown}
          disabled={isPaused}
          onResume={handleResume}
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

      {showResultModal && result && exam && (
        <div className={styles.resultOverlay}>
          <div className={styles.resultModal}>
            <h2 className={styles.resultTitle}>Exam Result</h2>
            <div
              className={styles.resultPie}
              style={{ '--result-pie-fraction': result.toeicScore / exam.totalScore } as CSSProperties}
            >
              <div className={styles.resultPieCenter}>
                <span className={styles.resultToeic}>{result.toeicScore}</span>
                <span className={styles.resultToeicLabel}>/ {exam.totalScore}</span>
              </div>
            </div>
            <p className={styles.resultScore}>
              Correct: {result.correctCount} / {result.totalQuestions}
            </p>
            <Button variant="primary" onClick={handleViewResultDetail}>
              View Detail
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}
