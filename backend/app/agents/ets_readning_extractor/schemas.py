from pydantic import BaseModel, Field

# --- Extract node (LLM, per-batch, page-relative) ---


class ExamMarker(BaseModel):
    name: str
    exam_id: str
    rel_start_page: int


class PartMarker(BaseModel):
    part_id: int
    rel_start_page: int


class ExtractedExamMetadata(BaseModel):
    exams: list[ExamMarker] = Field(default_factory=list)
    parts: list[PartMarker] = Field(default_factory=list)


class ExtractedQuestion(BaseModel):
    question_id: int
    question: str
    options: dict[str, str]
    rel_page: int


class ExtractedParagraph(BaseModel):
    paragraph: str
    rel_page: int
    related_question_ids: list[int] = Field(default_factory=list)


class ExtractedAnswerKey(BaseModel):
    exam_id: str
    answers: dict[str, str]


class BatchExtraction(BaseModel):
    metadata: ExtractedExamMetadata = Field(default_factory=ExtractedExamMetadata)
    questions: list[ExtractedQuestion] = Field(default_factory=list)
    paragraphs: list[ExtractedParagraph] = Field(default_factory=list)
    answers: list[ExtractedAnswerKey] = Field(default_factory=list)


# --- Aggregate node output (absolute pages, joined) ---


class AggregatedPartMeta(BaseModel):
    part_id: int
    page: int


class AggregatedExamMeta(BaseModel):
    exam_id: str
    name: str
    page: int
    parts: list[AggregatedPartMeta] = Field(default_factory=list)


class BookMetadata(BaseModel):
    book: str
    slug: str
    source_pdf: str
    total_pages: int
    exams: list[AggregatedExamMeta]
    answers: dict[str, dict[str, str]] = Field(default_factory=dict)


class AggregatedQuestion(BaseModel):
    question_id: int
    question: str
    options: dict[str, str]
    answer: str | None = None
    part_id: int
    paragraph_id: int | None = None
    page: int


class AggregatedParagraph(BaseModel):
    paragraph_id: int
    paragraph: str
    related_question_ids: list[int]
    part_id: int
    page: int


class AggregatedExam(BaseModel):
    exam_id: str
    name: str
    questions: list[AggregatedQuestion]
    paragraphs: list[AggregatedParagraph]
