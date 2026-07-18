import { findAttemptBookCodeForExam } from './attemptHistory'

export interface ExamQuestion {
  id: number
  part: number
  passage: string
  question: string
  options: Record<string, string>
  correctAnswer: string
  page: number
  explaination: string
  previewUrl: string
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
}

// Every question in this mock resolves to the same published page image —
// resources/ets_2026/images/page_0002.jpg, copied into public/exam-pages/.
const PREVIEW_URL = '/exam-pages/page_0002.jpg'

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

interface QuestionTemplate {
  question: string
  options: Record<string, string>
  correctAnswer: string
  explaination: string
}

interface PartSpec {
  part: number
  passage: string
  groupSize: number
  groupCount: number
  templates: QuestionTemplate[]
}

const PART_SPECS: PartSpec[] = [
  {
    part: 5,
    passage: '',
    groupSize: 1,
    groupCount: 6,
    templates: [
      {
        question: 'The manager asked all staff to submit their reports ______ Friday afternoon.',
        options: { A: 'by', B: 'among', C: 'into', D: 'onto' },
        correctAnswer: 'A',
        explaination: '"By" is used with a deadline to mean "no later than."',
      },
      {
        question: 'Employees who complete the training will receive a certificate of ______.',
        options: { A: 'complete', B: 'completion', C: 'completed', D: 'completing' },
        correctAnswer: 'B',
        explaination: 'A noun is required after "of"; "completion" is the correct noun form.',
      },
      {
        question: 'The new printer is much ______ than the old one.',
        options: { A: 'fast', B: 'faster', C: 'fastest', D: 'more fast' },
        correctAnswer: 'B',
        explaination: 'A comparative adjective is needed with "than."',
      },
    ],
  },
  {
    part: 6,
    passage:
      'Memo: All employees ______ (1) to attend the safety briefing scheduled for next Tuesday. The session will cover updated evacuation procedures. ______ (2), attendance will be recorded for compliance purposes. Please arrive on time, as the doors will close ______ (3) the briefing begins.',
    groupSize: 3,
    groupCount: 2,
    templates: [
      {
        question: '(1) Choose the best word to complete the memo.',
        options: { A: 'require', B: 'required', C: 'are required', D: 'requiring' },
        correctAnswer: 'C',
        explaination: 'The passive "are required" correctly matches the plural subject "employees."',
      },
      {
        question: '(2) Choose the best word to complete the memo.',
        options: { A: 'Additionally', B: 'Otherwise', C: 'Instead', D: 'Nevertheless' },
        correctAnswer: 'A',
        explaination: '"Additionally" logically adds a further point about attendance being recorded.',
      },
      {
        question: '(3) Choose the best word to complete the memo.',
        options: { A: 'after', B: 'once', C: 'during', D: 'until' },
        correctAnswer: 'B',
        explaination: '"Once" correctly signals the doors close as soon as the briefing starts.',
      },
    ],
  },
  {
    part: 7,
    passage:
      'Notice: Starting next Monday, the main office will open at 9 a.m. instead of 8 a.m. Employees with questions about the new policy should contact the HR department.',
    groupSize: 4,
    groupCount: 2,
    templates: [
      {
        question: 'What is the main purpose of the notice?',
        options: {
          A: 'To announce a change in office hours',
          B: 'To advertise a job opening',
          C: 'To request feedback on a product',
          D: 'To promote a company event',
        },
        correctAnswer: 'A',
        explaination: 'The notice states the office will now open at 9 a.m. instead of 8 a.m., which is a change in office hours.',
      },
      {
        question: 'According to the passage, who should employees contact for questions?',
        options: {
          A: 'The receptionist',
          B: 'Their direct supervisor',
          C: 'The HR department',
          D: 'The IT helpdesk',
        },
        correctAnswer: 'C',
        explaination: 'The passage directs employees with questions to reach out to the HR department.',
      },
      {
        question: 'The word "commence" in paragraph 2 is closest in meaning to',
        options: { A: 'end', B: 'begin', C: 'delay', D: 'cancel' },
        correctAnswer: 'B',
        explaination: '"Commence" means to begin or start something.',
      },
      {
        question: 'What will most likely happen next week?',
        options: {
          A: 'A new policy will take effect',
          B: 'The office will be closed',
          C: 'A survey will be distributed',
          D: 'Staff will relocate',
        },
        correctAnswer: 'A',
        explaination: 'The passage states the new policy takes effect starting next Monday.',
      },
    ],
  },
]

// Every group (a passage + its questions, or a single Part 5 sentence) becomes one book
// page. Only one page image is available locally (page_0002.jpg), so every group reuses
// it — the `page` number stays distinct per group so pages/parts remain independently
// addressable once real page images are wired up.
const STARTING_PAGE = 2

function buildQuestions(): ExamQuestion[] {
  const questions: ExamQuestion[] = []
  let id = 1
  let page = STARTING_PAGE

  for (const spec of PART_SPECS) {
    for (let group = 0; group < spec.groupCount; group++) {
      for (let slot = 0; slot < spec.groupSize; slot++) {
        const template = spec.templates[slot % spec.templates.length]
        questions.push({
          id: id++,
          part: spec.part,
          passage: slot === 0 ? spec.passage : '',
          question: `Q${questions.length + 1}. ${template.question}`,
          options: template.options,
          correctAnswer: template.correctAnswer,
          page,
          explaination: template.explaination,
          previewUrl: PREVIEW_URL,
        })
      }
      page++
    }
  }

  return questions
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

const EXAM_META: Record<string, { bookCode: string; bookName: string; examName: string; durationSeconds: number }> = {
  ets_2026_01: { bookCode: 'ets_2026', bookName: 'TOEIC RC 1000', examName: 'Test 1', durationSeconds: 7200 },
  ets_2026_02: { bookCode: 'ets_2026', bookName: 'TOEIC RC 1000', examName: 'Test 2', durationSeconds: 7200 },
  ets_2026_03: { bookCode: 'ets_2026', bookName: 'TOEIC RC 1000', examName: 'Test 3', durationSeconds: 7200 },
  ets_2026_04: { bookCode: 'ets_2026', bookName: 'TOEIC RC 1000', examName: 'Test 4', durationSeconds: 7200 },
}

function metaForExam(examCode: string) {
  return (
    EXAM_META[examCode] ?? {
      bookCode: findAttemptBookCodeForExam(examCode) ?? 'unknown_book',
      bookName: 'TOEIC RC 1000',
      examName: examCode,
      durationSeconds: 7200,
    }
  )
}

// Mock data standing in for a future `GET /exams/{examCode}` endpoint.
// Response mirrors `exam.questions` from docs/database_definitions.md, with each
// question's `page` resolved to a `previewUrl` image by the API.
export function fetchExamDetail(examCode: string): Promise<ExamDetail> {
  const meta = metaForExam(examCode)
  const questions = buildQuestions()

  const result: ExamDetail = {
    examCode,
    bookCode: meta.bookCode,
    bookName: meta.bookName,
    examName: meta.examName,
    durationSeconds: meta.durationSeconds,
    totalQuestions: questions.length,
    totalScore: 495,
    questions,
  }

  return new Promise((resolve) => setTimeout(() => resolve(result), 200))
}

// TOEIC Reading conversion is a fixed lookup table in real life; this is a
// simplified linear approximation (5 - 495 scaled by percent correct, rounded to 5).
export function computeToeicScore(correctCount: number, totalQuestions: number): number {
  if (totalQuestions === 0) return 5
  const raw = 5 + (correctCount / totalQuestions) * 490
  return Math.min(495, Math.max(5, Math.round(raw / 5) * 5))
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

interface StoredAttempt extends SubmitAttemptResult {
  examCode: string
  answers: AttemptAnswers
}

const submittedAttempts = new Map<number, StoredAttempt>()
let nextAttemptId = 5000

export function submitExamAttempt(exam: ExamDetail, answers: AttemptAnswers): Promise<SubmitAttemptResult> {
  const correctCount = exam.questions.reduce(
    (count, question) => (answers[question.id] === question.correctAnswer ? count + 1 : count),
    0,
  )
  const toeicScore = computeToeicScore(correctCount, exam.totalQuestions)
  const attemptId = nextAttemptId++

  const result: SubmitAttemptResult = { attemptId, correctCount, totalQuestions: exam.totalQuestions, toeicScore }
  submittedAttempts.set(attemptId, { ...result, examCode: exam.examCode, answers })

  return new Promise((resolve) => setTimeout(() => resolve(result), 200))
}

export interface AttemptReviewDetail extends ExamDetail {
  attemptId: number
  answers: AttemptAnswers
  correctCount: number
  toeicScore: number
}

// Deterministic pseudo-random answers for attempts that weren't submitted in this
// session (e.g. opened directly from Attempt History) — stands in for a future
// `GET /attempts/{attemptId}` endpoint that would return the stored `answers`.
function synthesizeAnswers(attemptId: number, exam: ExamDetail): AttemptAnswers {
  const answers: AttemptAnswers = {}
  exam.questions.forEach((question, index) => {
    const shouldBeCorrect = (attemptId + index) % 5 !== 0
    if (shouldBeCorrect) {
      answers[question.id] = question.correctAnswer
      return
    }
    const keys = Object.keys(question.options)
    const wrongOptions = keys.filter((key) => key !== question.correctAnswer)
    answers[question.id] = wrongOptions[index % wrongOptions.length]
  })
  return answers
}

export async function fetchAttemptReviewDetail(
  attemptId: number,
  examCode: string,
): Promise<AttemptReviewDetail> {
  const exam = await fetchExamDetail(examCode)
  const stored = submittedAttempts.get(attemptId)
  const answers = stored?.answers ?? synthesizeAnswers(attemptId, exam)
  const correctCount = exam.questions.reduce(
    (count, question) => (answers[question.id] === question.correctAnswer ? count + 1 : count),
    0,
  )

  return {
    ...exam,
    attemptId,
    answers,
    correctCount,
    toeicScore: computeToeicScore(correctCount, exam.totalQuestions),
  }
}
