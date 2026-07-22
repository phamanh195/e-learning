import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Button } from '../../components/Button/Button'
import {
  DEFAULT_ATTEMPT_HISTORY_PAGE_SIZE,
  MAX_ATTEMPT_HISTORY_PAGE_SIZE,
  fetchAttemptHistory,
  getAttemptBookOptions,
  getAttemptExamOptions,
} from '../../lib/attemptHistory'
import type { AttemptBookOption, AttemptExamOption, AttemptRecord } from '../../lib/attemptHistory'
import { usePageBreadcrumb } from '../../lib/pageMeta'
import styles from './AttemptHistory.module.css'

const PAGE_SIZE_OPTIONS = [20, 30, 50]

export function AttemptHistory() {
  usePageBreadcrumb({ title: 'Attempt History' })
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  const [bookCode, setBookCode] = useState(() => searchParams.get('bookCode') ?? '')
  const [examCode, setExamCode] = useState(() => searchParams.get('examCode') ?? '')
  const [bookOptions, setBookOptions] = useState<AttemptBookOption[]>([])
  const [examOptions, setExamOptions] = useState<AttemptExamOption[]>([])
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(DEFAULT_ATTEMPT_HISTORY_PAGE_SIZE)
  const [attempts, setAttempts] = useState<AttemptRecord[]>([])
  const [totalAttempts, setTotalAttempts] = useState(0)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getAttemptBookOptions().then(setBookOptions)
  }, [])

  useEffect(() => {
    if (!bookCode) {
      setExamOptions([])
      return
    }
    let cancelled = false
    getAttemptExamOptions(bookCode).then((options) => {
      if (!cancelled) setExamOptions(options)
    })
    return () => {
      cancelled = true
    }
  }, [bookCode])

  useEffect(() => {
    let cancelled = false
    setLoading(true)

    fetchAttemptHistory({ bookCode, examCode, page, pageSize }).then((result) => {
      if (cancelled) return
      setAttempts(result.attempts)
      setTotalAttempts(result.totalAttempts)
      setLoading(false)
    })

    return () => {
      cancelled = true
    }
  }, [bookCode, examCode, page, pageSize])

  const totalPages = Math.max(1, Math.ceil(totalAttempts / pageSize))

  function handleBookChange(value: string) {
    setBookCode(value)
    setExamCode('')
    setPage(1)
  }

  function handleExamChange(value: string) {
    setExamCode(value)
    setPage(1)
  }

  function handlePageSizeChange(value: number) {
    setPageSize(Math.min(MAX_ATTEMPT_HISTORY_PAGE_SIZE, Math.max(1, value)))
    setPage(1)
  }

  function handleViewAttempt(attemptId: number) {
    navigate(`/attempts/${attemptId}`)
  }

  function handleReattempt(examCodeForAttempt: string) {
    navigate(`/exams/${examCodeForAttempt}/take`)
  }

  return (
    <section className={styles.page}>
      <div className={styles.filterRow}>
        <label className={styles.filterLabel}>
          Book
          <select
            className={styles.filterSelect}
            value={bookCode}
            onChange={(event) => handleBookChange(event.target.value)}
          >
            <option value="">All books</option>
            {bookOptions.map((book) => (
              <option key={book.bookCode} value={book.bookCode}>
                {book.name}
              </option>
            ))}
          </select>
        </label>

        <label className={styles.filterLabel}>
          Exam
          <select
            className={styles.filterSelect}
            value={examCode}
            disabled={!bookCode}
            onChange={(event) => handleExamChange(event.target.value)}
          >
            <option value="">All exams</option>
            {examOptions.map((exam) => (
              <option key={exam.examCode} value={exam.examCode}>
                {exam.name}
              </option>
            ))}
          </select>
        </label>
      </div>

      {loading && <p className={styles.status}>Loading...</p>}

      {!loading && attempts.length === 0 && (
        <p className={styles.status}>No attempts yet.</p>
      )}

      {!loading && attempts.length > 0 && (
        <table className={styles.table}>
          <thead>
            <tr>
              <th>ID</th>
              <th>Book name</th>
              <th>Exam name</th>
              <th>Attempt at</th>
              <th>Correct %</th>
              <th>TOEIC score</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {attempts.map((attempt) => (
              <tr key={attempt.id}>
                <td>{attempt.id}</td>
                <td>{attempt.bookName}</td>
                <td>{attempt.examName}</td>
                <td>{attempt.attemptAt}</td>
                <td>{attempt.correctPercent}%</td>
                <td>{attempt.toeicScore}</td>
                <td className={styles.actionsCell}>
                  <Button variant="secondary" onClick={() => handleViewAttempt(attempt.id)}>
                    View
                  </Button>
                  <Button variant="primary" onClick={() => handleReattempt(attempt.examCode)}>
                    Re-attempt
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {!loading && totalAttempts > 0 && (
        <div className={styles.pagination}>
          <label className={styles.pageSizeLabel}>
            Attempts per page
            <select
              className={styles.pageSizeSelect}
              value={pageSize}
              onChange={(event) => handlePageSizeChange(Number(event.target.value))}
            >
              {PAGE_SIZE_OPTIONS.map((size) => (
                <option key={size} value={size}>
                  {size}
                </option>
              ))}
            </select>
          </label>

          <Button
            variant="secondary"
            disabled={page <= 1}
            onClick={() => setPage((current) => Math.max(1, current - 1))}
          >
            Prev
          </Button>
          <span className={styles.pageLabel}>
            Page {page} of {totalPages}
          </span>
          <Button
            variant="secondary"
            disabled={page >= totalPages}
            onClick={() => setPage((current) => Math.min(totalPages, current + 1))}
          >
            Next
          </Button>
        </div>
      )}
    </section>
  )
}
