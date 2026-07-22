import { apiFetch } from './api'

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

interface ExamSummaryDto {
  exam_code: string
  name: string
  duration_seconds: number
  total_questions: number
  taken: boolean
  latest_score: number | null
  latest_correct_percent: number | null
  latest_attempted_at: string | null
}

interface BookWithExamsDto {
  book_code: string
  name: string
  created_at: string
  exams: ExamSummaryDto[]
}

interface PaginatedResponse<T> {
  data: T[]
  metadata: { page: number; page_size: number; total_items: number; total_pages: number }
}

export interface ExamListResult {
  books: BookGroup[]
  page: number
  pageSize: number
  totalBooks: number
}

export function formatShortDate(isoDate: string): string {
  return isoDate.slice(0, 10).replaceAll('-', '/')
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

export async function fetchExamList({
  search = '',
  page = 1,
  pageSize = DEFAULT_EXAM_LIST_PAGE_SIZE,
}: FetchExamListParams): Promise<ExamListResult> {
  const params = new URLSearchParams()
  if (search.trim()) params.set('search', search.trim())
  params.set('page', String(page))
  params.set('page_size', String(pageSize))

  const response = await apiFetch<PaginatedResponse<BookWithExamsDto>>(`/books?${params.toString()}`)

  const books: BookGroup[] = response.data.map((book) => ({
    bookCode: book.book_code,
    name: book.name,
    publishDate: book.created_at,
    exams: book.exams.map((exam) => ({
      examCode: exam.exam_code,
      name: exam.name,
      durationSeconds: exam.duration_seconds,
      totalQuestions: exam.total_questions,
      taken: exam.taken,
      latestScore: exam.latest_score,
      latestCorrectPercent: exam.latest_correct_percent,
      latestAttemptDate: exam.latest_attempted_at,
    })),
  }))

  return {
    books,
    page: response.metadata.page,
    pageSize: response.metadata.page_size,
    totalBooks: response.metadata.total_items,
  }
}
