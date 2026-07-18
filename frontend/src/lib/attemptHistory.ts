export interface AttemptRecord {
  id: number
  bookCode: string
  bookName: string
  examCode: string
  examName: string
  attemptAt: string
  correctPercent: number
  toeicScore: number
}

export interface AttemptBookOption {
  bookCode: string
  name: string
}

export interface AttemptExamOption {
  examCode: string
  name: string
}

export interface AttemptHistoryResult {
  attempts: AttemptRecord[]
  page: number
  pageSize: number
  totalAttempts: number
}

// Mock data standing in for a future `GET /attempts` endpoint.
// Shape mirrors `book` + `exam` + `exam_attempt` from docs/database_definitions.md.
const MOCK_ATTEMPTS: AttemptRecord[] = [
  { id: 1042, bookCode: 'ets_2026', bookName: 'TOEIC RC 1000', examCode: 'ets_2026_03', examName: 'Test 3', attemptAt: '2026-07-17T14:20:00', correctPercent: 82, toeicScore: 850 },
  { id: 1038, bookCode: 'ets_2026', bookName: 'TOEIC RC 1000', examCode: 'ets_2026_02', examName: 'Test 2', attemptAt: '2026-07-10T09:05:00', correctPercent: 74, toeicScore: 780 },
  { id: 1021, bookCode: 'ets_2025_lc', bookName: 'TOEIC LC 900', examCode: 'ets_2025_lc_02', examName: 'Test 2', attemptAt: '2026-06-30T19:40:00', correctPercent: 65, toeicScore: 690 },
  { id: 1015, bookCode: 'ets_2026', bookName: 'TOEIC RC 1000', examCode: 'ets_2026_01', examName: 'Test 1', attemptAt: '2026-06-12T08:15:00', correctPercent: 86, toeicScore: 850 },
  { id: 1009, bookCode: 'hackers_2025', bookName: 'Hackers TOEIC Reading', examCode: 'hackers_2025_03', examName: 'Test 3', attemptAt: '2026-05-28T16:50:00', correctPercent: 62, toeicScore: 610 },
  { id: 998, bookCode: 'ets_2024', bookName: 'TOEIC RC 2024 Edition', examCode: 'ets_2024_02', examName: 'Test 2', attemptAt: '2025-12-15T11:00:00', correctPercent: 82, toeicScore: 810 },
  { id: 991, bookCode: 'ets_2024', bookName: 'TOEIC RC 2024 Edition', examCode: 'ets_2024_01', examName: 'Test 1', attemptAt: '2025-12-01T10:30:00', correctPercent: 79, toeicScore: 780 },
  { id: 984, bookCode: 'ets_2023', bookName: 'TOEIC RC 2023 Edition', examCode: 'ets_2023_01', examName: 'Test 1', attemptAt: '2025-07-19T13:10:00', correctPercent: 70, toeicScore: 695 },
]

function formatAttemptAt(isoDateTime: string): string {
  return isoDateTime.replace('T', ' ').slice(0, 16)
}

export function getAttemptBookOptions(): AttemptBookOption[] {
  const seen = new Map<string, AttemptBookOption>()
  for (const attempt of MOCK_ATTEMPTS) {
    if (!seen.has(attempt.bookCode)) {
      seen.set(attempt.bookCode, { bookCode: attempt.bookCode, name: attempt.bookName })
    }
  }
  return [...seen.values()]
}

export function getAttemptExamOptions(bookCode: string): AttemptExamOption[] {
  const seen = new Map<string, AttemptExamOption>()
  for (const attempt of MOCK_ATTEMPTS) {
    if (attempt.bookCode !== bookCode) continue
    if (!seen.has(attempt.examCode)) {
      seen.set(attempt.examCode, { examCode: attempt.examCode, name: attempt.examName })
    }
  }
  return [...seen.values()]
}

export function findAttemptBookCodeForExam(examCode: string): string | null {
  return MOCK_ATTEMPTS.find((attempt) => attempt.examCode === examCode)?.bookCode ?? null
}

export function findAttemptRecordById(attemptId: number): AttemptRecord | null {
  return MOCK_ATTEMPTS.find((attempt) => attempt.id === attemptId) ?? null
}

export interface FetchAttemptHistoryParams {
  bookCode?: string
  examCode?: string
  page?: number
  pageSize?: number
}

export const DEFAULT_ATTEMPT_HISTORY_PAGE_SIZE = 20
export const MAX_ATTEMPT_HISTORY_PAGE_SIZE = 50

export function fetchAttemptHistory({
  bookCode = '',
  examCode = '',
  page = 1,
  pageSize = DEFAULT_ATTEMPT_HISTORY_PAGE_SIZE,
}: FetchAttemptHistoryParams): Promise<AttemptHistoryResult> {
  const clampedPageSize = Math.min(MAX_ATTEMPT_HISTORY_PAGE_SIZE, Math.max(1, pageSize))

  const filtered = MOCK_ATTEMPTS.filter((attempt) => {
    if (bookCode && attempt.bookCode !== bookCode) return false
    if (examCode && attempt.examCode !== examCode) return false
    return true
  })

  const sorted = [...filtered].sort((a, b) => (a.attemptAt < b.attemptAt ? 1 : -1))

  const start = (page - 1) * clampedPageSize
  const paged = sorted.slice(start, start + clampedPageSize).map((attempt) => ({
    ...attempt,
    attemptAt: formatAttemptAt(attempt.attemptAt),
  }))

  const result: AttemptHistoryResult = {
    attempts: paged,
    page,
    pageSize: clampedPageSize,
    totalAttempts: sorted.length,
  }

  // Simulate network latency so loading states are visible locally.
  return new Promise((resolve) => setTimeout(() => resolve(result), 200))
}
