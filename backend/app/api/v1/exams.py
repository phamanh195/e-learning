from fastapi import APIRouter, Query

from app.core.dependencies import CurrentUser, ExamServiceDep
from app.domain.constants.pagination import DEFAULT_BOOK_PAGE_SIZE, DEFAULT_PAGE, MAX_BOOK_PAGE_SIZE
from app.shared.schemas.base import DataResponse, Metadata, PaginatedResponse
from app.shared.schemas.exam import BookWithExams, ExamDetail
from app.shared.utils.pagination import total_pages

router = APIRouter(prefix="/api", tags=["exams"])


@router.get("/books")
async def browse_books(
    exam_service: ExamServiceDep,
    current_user: CurrentUser,
    search: str | None = None,
    page: int = Query(DEFAULT_PAGE, ge=1),
    page_size: int = Query(DEFAULT_BOOK_PAGE_SIZE, ge=1, le=MAX_BOOK_PAGE_SIZE),
) -> PaginatedResponse[BookWithExams]:
    data, total_items, limit = await exam_service.browse_books(
        current_user.id, search, page, page_size
    )
    metadata = Metadata(
        page=page,
        page_size=limit,
        total_items=total_items,
        total_pages=total_pages(total_items, limit),
    )
    return PaginatedResponse(data=data, metadata=metadata)


@router.get("/exams/{exam_code}")
async def get_exam(
    exam_code: str, exam_service: ExamServiceDep, current_user: CurrentUser
) -> DataResponse[ExamDetail]:
    del current_user  # auth-gated; not otherwise needed — exam content isn't user-scoped
    detail = await exam_service.get_exam(exam_code)
    return DataResponse(data=detail)
