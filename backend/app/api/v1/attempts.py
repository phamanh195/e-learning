from fastapi import APIRouter, Query

from app.core.dependencies import AttemptServiceDep, CurrentUser
from app.domain.constants.pagination import (
    DEFAULT_ATTEMPT_PAGE_SIZE,
    DEFAULT_PAGE,
    MAX_ATTEMPT_PAGE_SIZE,
)
from app.shared.schemas.attempt import (
    AttemptDetail,
    AttemptListItem,
    SubmitAttemptRequest,
    SubmitAttemptResult,
)
from app.shared.schemas.base import DataResponse, Metadata, PaginatedResponse
from app.shared.schemas.exam import BookFilterItem, ExamFilterItem
from app.shared.utils.pagination import total_pages

router = APIRouter(prefix="/api/attempts", tags=["attempts"])


@router.post("", status_code=201)
async def submit_attempt(
    body: SubmitAttemptRequest, attempt_service: AttemptServiceDep, current_user: CurrentUser
) -> DataResponse[SubmitAttemptResult]:
    result = await attempt_service.submit_attempt(current_user.id, body)
    return DataResponse(data=result)


@router.get("/filters/books")
async def list_filter_books(
    attempt_service: AttemptServiceDep, current_user: CurrentUser
) -> DataResponse[list[BookFilterItem]]:
    data = await attempt_service.list_filter_books(current_user.id)
    return DataResponse(data=data)


@router.get("/filters/exams")
async def list_filter_exams(
    book_code: str, attempt_service: AttemptServiceDep, current_user: CurrentUser
) -> DataResponse[list[ExamFilterItem]]:
    data = await attempt_service.list_filter_exams(current_user.id, book_code)
    return DataResponse(data=data)


@router.get("")
async def browse_attempts(
    attempt_service: AttemptServiceDep,
    current_user: CurrentUser,
    book_code: str | None = None,
    exam_code: str | None = None,
    page: int = Query(DEFAULT_PAGE, ge=1),
    page_size: int = Query(DEFAULT_ATTEMPT_PAGE_SIZE, ge=1, le=MAX_ATTEMPT_PAGE_SIZE),
) -> PaginatedResponse[AttemptListItem]:
    data, total_items, limit = await attempt_service.browse_attempts(
        current_user.id, book_code, exam_code, page, page_size
    )
    metadata = Metadata(
        page=page,
        page_size=limit,
        total_items=total_items,
        total_pages=total_pages(total_items, limit),
    )
    return PaginatedResponse(data=data, metadata=metadata)


@router.get("/{attempt_id}")
async def get_attempt_detail(
    attempt_id: int, attempt_service: AttemptServiceDep, current_user: CurrentUser
) -> DataResponse[AttemptDetail]:
    detail = await attempt_service.get_attempt_detail(current_user.id, attempt_id)
    return DataResponse(data=detail)
