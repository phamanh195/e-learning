import { useEffect, useState } from 'react'
import type { KeyboardEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '../../components/Button/Button'
import { TextInput } from '../../components/TextInput/TextInput'
import {
  DEFAULT_EXAM_LIST_PAGE_SIZE,
  MAX_EXAM_LIST_PAGE_SIZE,
  fetchExamList,
  formatDuration,
  formatShortDate,
} from '../../lib/exams'
import type { BookGroup } from '../../lib/exams'
import { usePageBreadcrumb } from '../../lib/pageMeta'
import styles from './ExamList.module.css'

const PAGE_SIZE_OPTIONS = [5, 10, 15, 20]

export function ExamList() {
  usePageBreadcrumb({ title: 'Exam Library' })
  const navigate = useNavigate()
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(DEFAULT_EXAM_LIST_PAGE_SIZE)
  const [books, setBooks] = useState<BookGroup[]>([])
  const [totalBooks, setTotalBooks] = useState(0)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    setLoading(true)

    fetchExamList({ search, page, pageSize }).then((result) => {
      if (cancelled) return
      setBooks(result.books)
      setTotalBooks(result.totalBooks)
      setLoading(false)
    })

    return () => {
      cancelled = true
    }
  }, [search, page, pageSize])

  useEffect(() => {
    const timeoutId = window.setTimeout(() => {
      setSearch(searchInput)
      setPage(1)
    }, 1000)

    return () => window.clearTimeout(timeoutId)
  }, [searchInput])

  const totalPages = Math.max(1, Math.ceil(totalBooks / pageSize))

  function handleSearchChange(value: string) {
    setSearchInput(value)
  }

  function handleSearchKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'Enter') {
      setSearch(searchInput)
      setPage(1)
    }
  }

  function handlePageSizeChange(value: number) {
    setPageSize(Math.min(MAX_EXAM_LIST_PAGE_SIZE, Math.max(1, value)))
    setPage(1)
  }

  function handleTakeExam(examCode: string) {
    navigate(`/exams/${examCode}/take`)
  }

  function handleViewHistory(bookCode: string, examCode: string) {
    const params = new URLSearchParams({ bookCode, examCode })
    navigate(`/attempt-history?${params.toString()}`)
  }

  return (
    <section className={styles.page}>
      <div className={styles.searchRow}>
        <TextInput
          label="Search book"
          placeholder="Search book..."
          value={searchInput}
          onChange={(event) => handleSearchChange(event.target.value)}
          onKeyDown={handleSearchKeyDown}
        />
      </div>

      {loading && <p className={styles.status}>Loading...</p>}

      {!loading && books.length === 0 && (
        <p className={styles.status}>No books match your search.</p>
      )}

      {!loading &&
        books.map((book) => (
          <section key={book.bookCode} className={styles.bookGroup}>
            <div className={styles.bookHeader}>
              <h2 className={styles.bookTitle}>{book.name}</h2>
            </div>

            <div className={styles.examGrid}>
              {book.exams.map((exam) => (
                <article key={exam.examCode} className={styles.examCard}>
                  <div className={styles.examInfo}>
                    <div className={styles.examCardHeader}>
                      <h3 className={styles.examName}>{exam.name}</h3>
                      {exam.taken ? (
                        <span className={styles.attemptLabel}>
                          {exam.latestCorrectPercent}% · {formatShortDate(exam.latestAttemptDate!)}
                        </span>
                      ) : (
                        <span className={styles.badgeNotTaken}>Not taken</span>
                      )}
                    </div>

                    <p className={styles.examMeta}>
                      {formatDuration(exam.durationSeconds)} · {exam.totalQuestions} questions
                    </p>
                  </div>

                  <div className={styles.divider} />

                  <div className={styles.examActions}>
                    <Button variant="primary" onClick={() => handleTakeExam(exam.examCode)}>
                      Take exam
                    </Button>
                    {exam.taken && (
                      <Button
                        variant="secondary"
                        onClick={() => handleViewHistory(book.bookCode, exam.examCode)}
                      >
                        View history
                      </Button>
                    )}
                  </div>
                </article>
              ))}
            </div>
          </section>
        ))}

      {!loading && totalBooks > 0 && (
        <div className={styles.pagination}>
          <label className={styles.pageSizeLabel}>
            Books per page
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
