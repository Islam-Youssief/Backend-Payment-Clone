import http
import logging

import api.controllers.base as base
import api.core.exceptions as exceptions
import api.files.excel_preview as excel_preview
import api.files.file_types as file_types
import api.files.storage as storage


class FilePreviewGetController:
    def __init__(self, flask_request, handler=None):
        self._flask_request = flask_request
        self._handler = handler or _FilePreviewGetHandler()

    def get(self, file_id):
        try:
            return _SheetPreviewSerializer(self._handler.handle(file_id)).serialize(), http.HTTPStatus.OK
        except exceptions.RecordNotFoundError as exc:
            return self._as_error_response(exc, http.HTTPStatus.NOT_FOUND)
        except exceptions.InvalidInputError as exc:
            return self._as_error_response(exc, http.HTTPStatus.BAD_REQUEST)
        except exceptions.UnreadableFileError as exc:
            return self._as_error_response(exc, http.HTTPStatus.UNPROCESSABLE_ENTITY)

    def _as_error_response(self, error, status):
        logging.error(f'Creating error response: {error} {status}')
        return base.CoreErrorSerializer(error, status).serialize(self._flask_request.path), status


class _FilePreviewGetHandler:
    def __init__(self, file_storage=None, preview_class=None):
        self._storage = file_storage or storage.FileStorage()
        self._preview_class = preview_class or excel_preview.ExcelPreview

    def handle(self, file_id) -> excel_preview.SheetPreview:
        path = self._storage.find(file_id)
        if file_types.FileTypes.BY_EXTENSION[path.suffix].kind != file_types.FileKind.EXCEL:
            message = f'File <{file_id}> is not an Excel file'
            raise exceptions.InvalidInputError(pname='fileId', invalid_value=str(file_id), message=message)
        return self._preview_class(path).build()


class _SheetPreviewSerializer:
    def __init__(self, preview):
        self._preview = preview

    def serialize(self):
        return {'sheet': self._preview.title, 'rows': self._preview.rows, 'truncated': self._preview.truncated}
