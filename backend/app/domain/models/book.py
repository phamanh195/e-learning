from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Book:
    id: int
    book_code: str
    name: str
    created_at: datetime
