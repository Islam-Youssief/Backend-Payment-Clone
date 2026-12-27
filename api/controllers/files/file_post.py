import dataclasses
import http
import logging
import zipfile

import werkzeug.exceptions as werkzeug_exceptions

import api.controllers.base as base
import api.core.exceptions as exceptions
import api.files.file_types as file_types
import api.files.storage as storage


MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_UNZIPPED_BYTES = 100 * 1024 * 1024
WORKBOOK_ENTRY = 'xl/workbook.xml'
FILE_FIELD = 'file'


@dataclasses.dataclass(frozen=True)
class StoredFile:
    id: str
    name: str
    kind: str


class FilePostController:
    def __init__(self, flask_request, validator=None, handler=None):
        self._flask_request = flask_request
        self._validator = validator or _FilePostValidator()
        self._handler = handler or _FilePostHandler()

    def post(self):
        self._flask_request.max_content_length = MAX_UPLOAD_BYTES
        try:
            files = self._flask_request.files
            self._validator.validate(files)
            stored_file = self._handler.handle(files[FILE_FIELD])
            return _StoredFileSerializer(stored_file).serialize(), http.HTTPStatus.CREATED
        except (exceptions.RequiredInputError, exceptions.InvalidInputError) as exc:
            return self._as_error_response(exc, http.HTTPStatus.BAD_REQUEST)
        except werkzeug_exceptions.RequestEntityTooLarge:
            return self._as_error_response(exceptions.FileTooLargeError(MAX_UPLOAD_BYTES), http.HTTPStatus.REQUEST_ENTITY_TOO_LARGE)

    def _as_error_response(self, error, status):
        logging.error(f'Creating error response: {error} {status}')
        return base.CoreErrorSerializer(error, status).serialize(self._flask_request.path), status


class _FilePostValidator:
    def __init__(self, max_unzipped_bytes=MAX_UNZIPPED_BYTES):
        self._max_unzipped_bytes = max_unzipped_bytes

    def validate(self, files):
        if FILE_FIELD not in files or not files[FILE_FIELD].filename:
            raise exceptions.RequiredInputError(FILE_FIELD)
        upload = files[FILE_FIELD]
        file_type = self._validate_extension(upload.filename)
        self._validate_signature(upload, file_type)
        if file_type.kind == file_types.FileKind.EXCEL:
            self._validate_workbook(upload)

    def _validate_extension(self, filename) -> file_types.FileType:
        file_type = file_types.FileTypes.BY_EXTENSION.get(file_types.FileTypes.extension_of(filename))
        if file_type is None:
            allowed = ', '.join(file_types.FileTypes.BY_EXTENSION)
            raise self._invalid_file(filename, f'File <{filename}> must be one of {allowed}')
        return file_type

    def _validate_signature(self, upload, file_type):
        first_bytes = upload.stream.read(len(file_type.signature))
        upload.stream.seek(0)
        if first_bytes != file_type.signature:
            raise self._invalid_file(upload.filename, f'The content of <{upload.filename}> does not match its extension')

    def _validate_workbook(self, upload):
        try:
            with zipfile.ZipFile(upload.stream) as archive:
                entries = {entry.filename: entry.file_size for entry in archive.infolist()}
        except (zipfile.BadZipFile, NotImplementedError, ValueError) as error:
            raise self._invalid_file(upload.filename, f'<{upload.filename}> is damaged') from error
        upload.stream.seek(0)
        if WORKBOOK_ENTRY not in entries:
            raise self._invalid_file(upload.filename, f'<{upload.filename}> is not an Excel workbook')
        if sum(entries.values()) > self._max_unzipped_bytes:
            raise self._invalid_file(upload.filename, f'<{upload.filename}> is too large once unzipped')

    def _invalid_file(self, filename, message) -> exceptions.InvalidInputError:
        return exceptions.InvalidInputError(pname=FILE_FIELD, invalid_value=filename, message=message)


class _FilePostHandler:
    def __init__(self, file_storage=None):
        self._storage = file_storage or storage.FileStorage()

    def handle(self, upload) -> StoredFile:
        extension = file_types.FileTypes.extension_of(upload.filename)
        file_id = self._storage.save(upload.read(), extension)
        return StoredFile(file_id, upload.filename, file_types.FileTypes.BY_EXTENSION[extension].kind)


class _StoredFileSerializer:
    def __init__(self, stored_file):
        self._stored_file = stored_file

    def serialize(self):
        return {'id': self._stored_file.id, 'name': self._stored_file.name, 'kind': self._stored_file.kind}
