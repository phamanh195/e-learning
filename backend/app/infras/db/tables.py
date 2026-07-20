"""SQLAlchemy Core table definitions — the schema described in docs/database_definitions.md.

One deviation from that doc: `exam_attempt` gets a `user_id` column even though the doc's
column table for `exam_attempt` omits it. The doc's own ERD declares
`USER ||--o{ EXAM_ATTEMPT : attempts`, and every user-scoped read in docs/api_integrations/
(exam list "taken" flag, attempt history, filters) requires it — so the column list is treated
as incomplete on that one point, not the relationship.
"""

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    Table,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB

metadata = MetaData()

user_table = Table(
    "user",
    metadata,
    Column("id", BigInteger, primary_key=True),
    Column("username", Text, nullable=False, unique=True),
    Column("hashed_password", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)

book_table = Table(
    "book",
    metadata,
    Column("id", BigInteger, primary_key=True),
    Column("book_code", Text, nullable=False, unique=True),
    Column("name", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)

exam_table = Table(
    "exam",
    metadata,
    Column("id", BigInteger, primary_key=True),
    Column("exam_code", Text, nullable=False, unique=True),
    Column("code", Text, ForeignKey("book.book_code"), nullable=False),
    Column("name", Text, nullable=False),
    Column("duration_seconds", Integer, nullable=False),
    Column("questions", JSONB, nullable=False),
    Column("total_questions", Integer, nullable=False),
    Column("total_score", Float, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    ),
)

exam_attempt_table = Table(
    "exam_attempt",
    metadata,
    Column("id", BigInteger, primary_key=True),
    Column("user_id", BigInteger, ForeignKey("user.id"), nullable=False),
    Column("book_code", Text, ForeignKey("book.book_code"), nullable=False),
    Column("exam_code", Text, ForeignKey("exam.exam_code"), nullable=False),
    Column("attempted_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True), nullable=True),
    Column("answers", JSONB, nullable=False),
    Column("total_corrections", Integer, nullable=False),
    Column("score", Float, nullable=False),
)
