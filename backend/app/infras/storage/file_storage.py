from typing import Protocol


class FileStorage(Protocol):
    def get_static_url(self, path: str) -> str: ...

    def get_presigned_view_url(self, path: str, expires_in: int = 3600) -> str: ...

    def get_presigned_upload_url(self, path: str, expires_in: int = 3600) -> str: ...


class LocalFileStorage:
    def __init__(self, url_prefix: str) -> None:
        self._url_prefix = url_prefix

    def get_static_url(self, path: str) -> str:
        return f"{self._url_prefix}/{path}"

    def get_presigned_view_url(self, path: str, expires_in: int = 3600) -> str:
        raise NotImplementedError

    def get_presigned_upload_url(self, path: str, expires_in: int = 3600) -> str:
        raise NotImplementedError
