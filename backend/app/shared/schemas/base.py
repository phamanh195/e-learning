from pydantic import BaseModel


class ErrorResponse(BaseModel):
    code: str
    msg: str
    detail: dict[str, list[str]] | None = None


class DataResponse[T](BaseModel):
    data: T


class Metadata(BaseModel):
    page: int
    page_size: int
    total_items: int
    total_pages: int


class PaginatedResponse[T](BaseModel):
    data: list[T]
    metadata: Metadata
