import { apiFetch } from './api'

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

interface AttemptListItemDto {
  id: number
  book_code: string
  book_name: string
  exam_code: string
  exam_name: string
  attempted_at: string
  correct_percent: number
  score: number
}

interface PaginatedResponse<T> {
  data: T[]
  metadata: { page: number; page_size: number; total_items: number; total_pages: number }
}

export interface AttemptHistoryResult {
  attempts: AttemptRecord[]
  page: number
  pageSize: number
  totalAttempts: number
}

function formatAttemptAt(isoDateTime: string): string {
  return isoDateTime.replace('T', ' ').slice(0, 16)
}

export async function getAttemptBookOptions(): Promise<AttemptBookOption[]> {
  const response = await apiFetch<{ data: { book_code: string; name: string }[] }>('/attempts/filters/books')
  return response.data.map((item) => ({ bookCode: item.book_code, name: item.name }))
}

export async function getAttemptExamOptions(bookCode: string): Promise<AttemptExamOption[]> {
  const params = new URLSearchParams({ book_code: bookCode })
  const response = await apiFetch<{ data: { exam_code: string; name: string }[] }>(
    `/attempts/filters/exams?${params.toString()}`,
  )
  return response.data.map((item) => ({ examCode: item.exam_code, name: item.name }))
}

export interface FetchAttemptHistoryParams {
  bookCode?: string
  examCode?: string
  page?: number
  pageSize?: number
}

export const DEFAULT_ATTEMPT_HISTORY_PAGE_SIZE = 20
export const MAX_ATTEMPT_HISTORY_PAGE_SIZE = 50

export async function fetchAttemptHistory({
  bookCode = '',
  examCode = '',
  page = 1,
  pageSize = DEFAULT_ATTEMPT_HISTORY_PAGE_SIZE,
}: FetchAttemptHistoryParams): Promise<AttemptHistoryResult> {
  const params = new URLSearchParams()
  if (bookCode) params.set('book_code', bookCode)
  if (examCode) params.set('exam_code', examCode)
  params.set('page', String(page))
  params.set('page_size', String(pageSize))

  const response = await apiFetch<PaginatedResponse<AttemptListItemDto>>(`/attempts?${params.toString()}`)

  const attempts: AttemptRecord[] = response.data.map((item) => ({
    id: item.id,
    bookCode: item.book_code,
    bookName: item.book_name,
    examCode: item.exam_code,
    examName: item.exam_name,
    attemptAt: formatAttemptAt(item.attempted_at),
    correctPercent: item.correct_percent,
    toeicScore: item.score,
  }))

  return {
    attempts,
    page: response.metadata.page,
    pageSize: response.metadata.page_size,
    totalAttempts: response.metadata.total_items,
  }
}
