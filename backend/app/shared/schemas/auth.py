from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    # `user.username` is the only credential column in database_definitions.md (no `email`).
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class AccessTokenData(BaseModel):
    access_token: str
