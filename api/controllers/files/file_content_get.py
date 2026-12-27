import dataclasses
import http
import logging

import api.controllers.base as base
import api.core.exceptions as exceptions
import api.files.file_types as file_types
import api.files.storage as storage


@dataclasses.dataclass(frozen=True)
class FileContent:
    content: bytes
    mimetype: str


class FileContentGetController:
    def __init__(self, flask_request, handler=None):
        self._flask_request = flask_request
        self._handler = handler or _FileContentGetHandler()

    def get(self, file_id):
        try:
            content, headers = _FileContentSerializer(self._handler.handle(file_id)).serialize()
            return content, http.HTTPStatus.OK, headers
        except exceptions.RecordNotFoundError as exc:
            return self._as_error_response(exc, http.HTTPStatus.NOT_FOUND)

    def _as_error_response(self, error, status):
        logging.error(f'Creating error response: {error} {status}')
        return base.CoreErrorSerializer(error, status).serialize(self._flask_request.path), status


class _FileContentGetHandler:
    def __init__(self, file_storage=None):
        self._storage = file_storage or storage.FileStorage()

    def handle(self, file_id) -> FileContent:
        path = self._storage.find(file_id)
        return FileContent(path.read_bytes(), file_types.FileTypes.BY_EXTENSION[path.suffix].mimetype)


class _FileContentSerializer:
    def __init__(self, file_content):
        self._file_content = file_content

    def serialize(self) -> tuple[bytes, dict[str, str]]:
        headers = {'Content-Type': self._file_content.mimetype, 'X-Content-Type-Options': 'nosniff'}
        return self._file_content.content, headers
