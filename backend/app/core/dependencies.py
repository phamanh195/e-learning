from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.config import settings
from app.core.security import decode_access_token
from app.domain.models.user import User
from app.exceptions import UnauthorizedError
from app.infras.db.engine import get_connection
from app.infras.storage.file_storage import FileStorage, LocalFileStorage
from app.repositories.attempt_repository import AttemptRepository
from app.repositories.exam_repository import ExamRepository
from app.repositories.user_repository import UserRepository
from app.services.attempt_service import AttemptService
from app.services.auth_service import AuthService
from app.services.exam_service import ExamService
from app.shared.messages import Messages

_bearer_scheme = HTTPBearer(auto_error=False)

DbConnection = Annotated[AsyncConnection, Depends(get_connection)]


def get_user_repository(conn: DbConnection) -> UserRepository:
    return UserRepository(conn)


def get_exam_repository(conn: DbConnection) -> ExamRepository:
    return ExamRepository(conn)


def get_attempt_repository(conn: DbConnection) -> AttemptRepository:
    return AttemptRepository(conn)


UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]
ExamRepositoryDep = Annotated[ExamRepository, Depends(get_exam_repository)]
AttemptRepositoryDep = Annotated[AttemptRepository, Depends(get_attempt_repository)]


def get_file_storage() -> FileStorage:
    return LocalFileStorage(settings.static_url)


FileStorageDep = Annotated[FileStorage, Depends(get_file_storage)]


def get_auth_service(user_repository: UserRepositoryDep) -> AuthService:
    return AuthService(user_repository)


def get_exam_service(
    exam_repository: ExamRepositoryDep,
    attempt_repository: AttemptRepositoryDep,
    file_storage: FileStorageDep,
) -> ExamService:
    return ExamService(exam_repository, attempt_repository, file_storage)


def get_attempt_service(
    attempt_repository: AttemptRepositoryDep,
    exam_repository: ExamRepositoryDep,
    file_storage: FileStorageDep,
) -> AttemptService:
    return AttemptService(attempt_repository, exam_repository, file_storage)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
ExamServiceDep = Annotated[ExamService, Depends(get_exam_service)]
AttemptServiceDep = Annotated[AttemptService, Depends(get_attempt_service)]


async def get_current_user(
    user_repository: UserRepositoryDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
) -> User:
    if credentials is None:
        raise UnauthorizedError(Messages.INVALID_ACCESS_TOKEN)

    user_id = decode_access_token(credentials.credentials)
    user = await user_repository.find_by_id(user_id)
    if user is None:
        raise UnauthorizedError(Messages.INVALID_ACCESS_TOKEN)
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
