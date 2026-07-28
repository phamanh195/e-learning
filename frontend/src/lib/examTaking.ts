import { apiFetch } from './api'

export interface ExamQuestion {
  id: number
  part: number
  question: string
  options: Record<string, string>
  correctAnswer: string
  page: number
  explaination: string
  previewUrl: string
  paragraphId: number | null
}

export interface ExamParagraph {
  paragraphId: number
  part: number
  paragraph: string
  relatedQuestionIds: number[]
}

export interface ExamDetail {
  examCode: string
  bookCode: string
  bookName: string
  examName: string
  durationSeconds: number
  totalQuestions: number
  totalScore: number
  questions: ExamQuestion[]
  paragraphs: ExamParagraph[]
}

export interface PartInfo {
  part: number
  name: string
  description: string
}

// TOEIC Reading section parts. Order here also drives tab order in the UI.
export const PART_LABELS: PartInfo[] = [
  { part: 5, name: 'Incomplete Sentences', description: 'Choose the word or phrase that best completes the sentence.' },
  { part: 6, name: 'Text Completion', description: 'Choose the best word, phrase, or sentence to complete each blank in the passage.' },
  { part: 7, name: 'Reading Comprehension', description: 'Read the passage(s) and answer the questions that follow.' },
]

interface QuestionPublicDto {
  id: number
  part: number
  question: string
  options: Record<string, string>
  page: number
  preview_url: string
  paragraph_id: number | null
}

interface QuestionWithAnswerDto extends QuestionPublicDto {
  correct_answer: string
  explaination: string
}

interface ParagraphPublicDto {
  paragraph_id: number
  part: number
  paragraph: string
  related_question_ids: number[]
}

interface ExamDetailDto {
  exam_code: string
  book_code: string
  book_name: string
  name: string
  duration_seconds: number
  total_questions: number
  total_score: number
  questions: QuestionPublicDto[]
  paragraphs: ParagraphPublicDto[]
}

function toExamQuestion(dto: QuestionPublicDto | QuestionWithAnswerDto): ExamQuestion {
  const withAnswer = dto as QuestionWithAnswerDto
  return {
    id: dto.id,
    part: dto.part,
    question: dto.question,
    options: dto.options,
    correctAnswer: withAnswer.correct_answer ?? '',
    page: dto.page,
    explaination: withAnswer.explaination ?? '',
    previewUrl: dto.preview_url,
    paragraphId: dto.paragraph_id,
  }
}

function toExamParagraph(dto: ParagraphPublicDto): ExamParagraph {
  return {
    paragraphId: dto.paragraph_id,
    part: dto.part,
    paragraph: dto.paragraph,
    relatedQuestionIds: dto.related_question_ids,
  }
}

export async function fetchExamDetail(examCode: string): Promise<ExamDetail> {
  const response = await apiFetch<{ data: ExamDetailDto }>(`/exams/${encodeURIComponent(examCode)}`)
  const dto = response.data

  return {
    examCode: dto.exam_code,
    bookCode: dto.book_code,
    bookName: dto.book_name,
    examName: dto.name,
    durationSeconds: dto.duration_seconds,
    totalQuestions: dto.total_questions,
    totalScore: dto.total_score,
    questions: dto.questions.map(toExamQuestion),
    paragraphs: dto.paragraphs.map(toExamParagraph),
  }
}

export interface ExamPage {
  page: number
  part: number
  previewUrl: string
  questionIds: number[]
}

export function groupQuestionsByPage(questions: ExamQuestion[]): ExamPage[] {
  const map = new Map<number, ExamPage>()
  for (const question of questions) {
    let group = map.get(question.page)
    if (!group) {
      group = { page: question.page, part: question.part, previewUrl: question.previewUrl, questionIds: [] }
      map.set(question.page, group)
    }
    group.questionIds.push(question.id)
  }
  return [...map.values()].sort((a, b) => a.page - b.page)
}

export interface ExamPart extends PartInfo {
  questionIds: number[]
}

export function groupQuestionsByPart(questions: ExamQuestion[]): ExamPart[] {
  const counts = new Map<number, number[]>()
  for (const question of questions) {
    const list = counts.get(question.part) ?? []
    list.push(question.id)
    counts.set(question.part, list)
  }
  return PART_LABELS.filter((label) => counts.has(label.part)).map((label) => ({
    ...label,
    questionIds: counts.get(label.part) ?? [],
  }))
}

export interface AttemptAnswers {
  [questionId: string]: string
}

export interface SubmitAttemptResult {
  attemptId: number
  correctCount: number
  totalQuestions: number
  toeicScore: number
}

interface SubmitAttemptResultDto {
  attempt_id: number
  total_corrections: number
  total_questions: number
  score: number
  completed_at: string
}

// `attemptedAt`/`completedAt` are wall-clock timestamps captured client-side (at Start
// and at submit) since pausing is client-only state the server never sees.
export async function submitExamAttempt(
  exam: ExamDetail,
  answers: AttemptAnswers,
  attemptedAt: Date,
  completedAt: Date,
): Promise<SubmitAttemptResult> {
  const response = await apiFetch<{ data: SubmitAttemptResultDto }>('/attempts', {
    method: 'POST',
    body: JSON.stringify({
      exam_code: exam.examCode,
      attempted_at: attemptedAt.toISOString(),
      completed_at: completedAt.toISOString(),
      answers,
    }),
  })
  const dto = response.data

  return {
    attemptId: dto.attempt_id,
    correctCount: dto.total_corrections,
    totalQuestions: dto.total_questions,
    toeicScore: dto.score,
  }
}

export interface AttemptReviewDetail extends ExamDetail {
  attemptId: number
  answers: AttemptAnswers
  correctCount: number
  toeicScore: number
}

interface AttemptDetailDto {
  attempt_id: number
  exam_code: string
  book_code: string
  book_name: string
  name: string
  total_questions: number
  total_corrections: number
  score: number
  completed_at: string
  answers: Record<string, string>
  questions: QuestionWithAnswerDto[]
  paragraphs: ParagraphPublicDto[]
}

export async function fetchAttemptReviewDetail(attemptId: number): Promise<AttemptReviewDetail> {
  const response = await apiFetch<{ data: AttemptDetailDto }>(`/attempts/${attemptId}`)
  const dto = response.data

  return {
    attemptId: dto.attempt_id,
    examCode: dto.exam_code,
    bookCode: dto.book_code,
    bookName: dto.book_name,
    examName: dto.name,
    durationSeconds: 0,
    totalQuestions: dto.total_questions,
    totalScore: 0,
    questions: dto.questions.map(toExamQuestion),
    paragraphs: dto.paragraphs.map(toExamParagraph),
    answers: dto.answers,
    correctCount: dto.total_corrections,
    toeicScore: dto.score,
  }
}
