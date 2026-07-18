export interface ExamCard {
  examCode: string
  name: string
  durationSeconds: number
  totalQuestions: number
  taken: boolean
  latestScore: number | null
  latestCorrectPercent: number | null
  latestAttemptDate: string | null
}

export interface BookGroup {
  bookCode: string
  name: string
  publishDate: string
  exams: ExamCard[]
}

export interface ExamListResult {
  books: BookGroup[]
  page: number
  pageSize: number
  totalBooks: number
}

// Mock data standing in for a future `GET /books?withExams=true` endpoint.
// Shape mirrors `book` + `exam` + `exam_attempt` from docs/database_definitions.md.
const MOCK_BOOKS: BookGroup[] = [
  {
    bookCode: 'ets_2026',
    name: 'TOEIC RC 1000',
    publishDate: '2026-05-01',
    exams: [
      { examCode: 'ets_2026_01', name: 'Test 1', durationSeconds: 7200, totalQuestions: 200, taken: true, latestScore: 850, latestCorrectPercent: 86, latestAttemptDate: '2026-06-12' },
      { examCode: 'ets_2026_02', name: 'Test 2', durationSeconds: 7200, totalQuestions: 200, taken: false, latestScore: null, latestCorrectPercent: null, latestAttemptDate: null },
      { examCode: 'ets_2026_03', name: 'Test 3', durationSeconds: 7200, totalQuestions: 200, taken: true, latestScore: 720, latestCorrectPercent: 73, latestAttemptDate: '2026-06-20' },
      { examCode: 'ets_2026_04', name: 'Test 4', durationSeconds: 7200, totalQuestions: 200, taken: false, latestScore: null, latestCorrectPercent: null, latestAttemptDate: null },
    ],
  },
  {
    bookCode: 'ets_2025_lc',
    name: 'TOEIC LC 900',
    publishDate: '2026-03-15',
    exams: [
      { examCode: 'ets_2025_lc_01', name: 'Test 1', durationSeconds: 2700, totalQuestions: 100, taken: false, latestScore: null, latestCorrectPercent: null, latestAttemptDate: null },
      { examCode: 'ets_2025_lc_02', name: 'Test 2', durationSeconds: 2700, totalQuestions: 100, taken: true, latestScore: 905, latestCorrectPercent: 96, latestAttemptDate: '2026-04-02' },
    ],
  },
  {
    bookCode: 'hackers_2025',
    name: 'Hackers TOEIC Reading',
    publishDate: '2026-01-20',
    exams: [
      { examCode: 'hackers_2025_01', name: 'Test 1', durationSeconds: 4500, totalQuestions: 100, taken: false, latestScore: null, latestCorrectPercent: null, latestAttemptDate: null },
      { examCode: 'hackers_2025_02', name: 'Test 2', durationSeconds: 4500, totalQuestions: 100, taken: false, latestScore: null, latestCorrectPercent: null, latestAttemptDate: null },
      { examCode: 'hackers_2025_03', name: 'Test 3', durationSeconds: 4500, totalQuestions: 100, taken: true, latestScore: 610, latestCorrectPercent: 62, latestAttemptDate: '2026-02-08' },
    ],
  },
  {
    bookCode: 'ets_2024',
    name: 'TOEIC RC 2024 Edition',
    publishDate: '2025-11-02',
    exams: [
      { examCode: 'ets_2024_01', name: 'Test 1', durationSeconds: 7200, totalQuestions: 200, taken: true, latestScore: 780, latestCorrectPercent: 79, latestAttemptDate: '2025-12-01' },
      { examCode: 'ets_2024_02', name: 'Test 2', durationSeconds: 7200, totalQuestions: 200, taken: true, latestScore: 810, latestCorrectPercent: 82, latestAttemptDate: '2025-12-15' },
    ],
  },
  {
    bookCode: 'longman_2025',
    name: 'Longman TOEIC Prep',
    publishDate: '2025-09-18',
    exams: [
      { examCode: 'longman_2025_01', name: 'Test 1', durationSeconds: 7200, totalQuestions: 200, taken: false, latestScore: null, latestCorrectPercent: null, latestAttemptDate: null },
    ],
  },
  {
    bookCode: 'ets_2023',
    name: 'TOEIC RC 2023 Edition',
    publishDate: '2025-06-30',
    exams: [
      { examCode: 'ets_2023_01', name: 'Test 1', durationSeconds: 7200, totalQuestions: 200, taken: true, latestScore: 695, latestCorrectPercent: 70, latestAttemptDate: '2025-07-19' },
      { examCode: 'ets_2023_02', name: 'Test 2', durationSeconds: 7200, totalQuestions: 200, taken: false, latestScore: null, latestCorrectPercent: null, latestAttemptDate: null },
      { examCode: 'ets_2023_03', name: 'Test 3', durationSeconds: 7200, totalQuestions: 200, taken: false, latestScore: null, latestCorrectPercent: null, latestAttemptDate: null },
    ],
  },
]

export function formatShortDate(isoDate: string): string {
  return isoDate.replaceAll('-', '/')
}

export function formatDuration(durationSeconds: number): string {
  const minutes = Math.round(durationSeconds / 60)
  const hours = Math.floor(minutes / 60)
  const remainingMinutes = minutes % 60

  if (hours === 0) return `${remainingMinutes} min`
  if (remainingMinutes === 0) return `${hours}h`
  return `${hours}h ${remainingMinutes}min`
}

export interface FetchExamListParams {
  search?: string
  page?: number
  pageSize?: number
}

export const DEFAULT_EXAM_LIST_PAGE_SIZE = 5
export const MAX_EXAM_LIST_PAGE_SIZE = 20

export function fetchExamList({
  search = '',
  page = 1,
  pageSize = DEFAULT_EXAM_LIST_PAGE_SIZE,
}: FetchExamListParams): Promise<ExamListResult> {
  const clampedPageSize = Math.min(MAX_EXAM_LIST_PAGE_SIZE, Math.max(1, pageSize))

  const term = search.trim().toLowerCase()
  const filtered = term
    ? MOCK_BOOKS.filter((book) => book.name.toLowerCase().includes(term))
    : MOCK_BOOKS

  const sorted = [...filtered].sort((a, b) => (a.publishDate < b.publishDate ? 1 : -1))

  const start = (page - 1) * clampedPageSize
  const paged = sorted.slice(start, start + clampedPageSize)

  const result: ExamListResult = {
    books: paged,
    page,
    pageSize: clampedPageSize,
    totalBooks: sorted.length,
  }

  // Simulate network latency so loading states are visible locally.
  return new Promise((resolve) => setTimeout(() => resolve(result), 200))
}
