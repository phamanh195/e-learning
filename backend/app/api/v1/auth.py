from fastapi import APIRouter, Request, Response

from app.core.config import settings
from app.core.dependencies import AuthServiceDep
from app.shared.schemas.auth import AccessTokenData, LoginRequest
from app.shared.schemas.base import DataResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_refresh_token_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=settings.refresh_token_cookie_name,
        value=refresh_token,
        httponly=True,
        secure=settings.refresh_token_cookie_secure,
        samesite="lax",
        path=settings.refresh_token_cookie_path,
        max_age=settings.refresh_token_ttl_seconds,
    )


@router.post("/login")
async def login(
    body: LoginRequest, response: Response, auth_service: AuthServiceDep
) -> DataResponse[AccessTokenData]:
    access_token_data, refresh_token = await auth_service.login(body.username, body.password)
    _set_refresh_token_cookie(response, refresh_token)
    return DataResponse(data=access_token_data)


@router.post("/refresh")
async def refresh(request: Request, auth_service: AuthServiceDep) -> DataResponse[AccessTokenData]:
    refresh_token = request.cookies.get(settings.refresh_token_cookie_name)
    access_token_data = await auth_service.refresh(refresh_token)
    return DataResponse(data=access_token_data)


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
    response.delete_cookie(
        key=settings.refresh_token_cookie_name, path=settings.refresh_token_cookie_path
    )
