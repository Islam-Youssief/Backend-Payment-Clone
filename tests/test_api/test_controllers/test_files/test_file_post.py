import http
import io
import unittest
import zipfile

import openpyxl
import werkzeug.datastructures as datastructures
import werkzeug.exceptions as werkzeug_exceptions
from assertpy import assert_that

import api.controllers.files.file_post as file_post
import api.core.exceptions as exceptions
import api.files.file_types as file_types
import api.files.storage as storage


class TestFilePostController(unittest.TestCase):
    def setUp(self):
        self.request = RequestDouble({'file': 'upload'})
        self.validator = ValidatorDouble()
        self.handler = HandlerDouble()
        self.controller = file_post.FilePostController(self.request, self.validator, self.handler)

    def test_post_returns_the_stored_file_with_created(self):
        response, status_code = self.controller.post()

        assert_that(status_code).is_equal_to(http.HTTPStatus.CREATED)
        assert_that(response).is_equal_to({'id': 'file-1', 'name': 'photo.png', 'kind': file_types.FileKind.IMAGE})
        assert_that(self.validator.received_files).is_equal_to(self.request.files)
        assert_that(self.handler.received_upload).is_equal_to('upload')

    def test_invalid_input_is_a_bad_request_and_is_not_handled(self):
        for error in (exceptions.RequiredInputError('file'), exceptions.InvalidInputError('file', 'notes.txt')):
            with self.subTest(error=error):
                self.validator.error = error

                response, status_code = self.controller.post()

                assert_that(status_code).is_equal_to(http.HTTPStatus.BAD_REQUEST)
                assert_that(response['message']).is_equal_to(error.message)
                assert_that(self.handler.received_upload).is_none()

    def test_an_upload_over_the_limit_is_too_large(self):
        self.request.error = werkzeug_exceptions.RequestEntityTooLarge()

        response, status_code = self.controller.post()

        assert_that(self.request.max_content_length).is_equal_to(file_post.MAX_UPLOAD_BYTES)
        assert_that(status_code).is_equal_to(http.HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        assert_that(response['data']).is_equal_to({'max_bytes': file_post.MAX_UPLOAD_BYTES})

    def test_default_collaborators_are_real(self):
        controller = file_post.FilePostController(self.request)

        assert_that(controller._validator).is_instance_of(file_post._FilePostValidator)
        assert_that(controller._handler).is_instance_of(file_post._FilePostHandler)


class TestFilePostValidator(unittest.TestCase):
    def setUp(self):
        self.validator = file_post._FilePostValidator()

    def test_supported_files_are_accepted_and_left_ready_to_read(self):
        files = {
            'photo.png': file_types.PNG.signature,
            'photo.jpg': file_types.JPEG.signature,
            'PHOTO.JPEG': file_types.JPEG.signature,
            'invoice.pdf': file_types.PDF.signature,
            'report.xlsx': self._get_dummy_workbook(),
        }
        for filename, content in files.items():
            with self.subTest(filename):
                upload = self._get_dummy_upload(filename, content)

                self.validator.validate({'file': upload})

                assert_that(upload.read()).is_equal_to(content)

    def test_a_missing_file_is_required(self):
        for files in ({}, {'file': self._get_dummy_upload('', b'')}):
            with self.subTest(files=files):
                assert_that(self.validator.validate).raises(exceptions.RequiredInputError).when_called_with(files).contains('file')

    def test_other_extensions_are_rejected(self):
        for filename in ('page.html', 'drawing.svg', 'old.xls', 'photo.png.exe', 'photo'):
            with self.subTest(filename):
                self._assert_rejected(filename, file_types.PNG.signature, 'must be one of')

    def test_content_that_does_not_match_the_extension_is_rejected(self):
        for filename in ('photo.png', 'photo.jpg', 'invoice.pdf', 'report.xlsx'):
            for content in (b'<script>alert(1)</script>', b''):
                with self.subTest(filename=filename, content=content):
                    self._assert_rejected(filename, content, 'does not match its extension')

    def test_a_damaged_workbook_is_rejected(self):
        self._assert_rejected('report.xlsx', file_types.XLSX.signature + b'rest', 'is damaged')

    def test_a_zip_version_that_cannot_be_read_is_rejected(self):
        content = bytearray(self._get_dummy_workbook())
        version_offset = 6
        content[content.find(b'PK\x01\x02') + version_offset] = 99

        self._assert_rejected('report.xlsx', bytes(content), 'is damaged')

    def test_a_zip_with_an_undecodable_entry_name_is_rejected(self):
        content = self._get_dummy_zip({'é': b'text'}).replace('é'.encode(), b'\xff\xff')

        self._assert_rejected('report.xlsx', content, 'is damaged')

    def test_another_kind_of_zip_is_not_a_workbook(self):
        self._assert_rejected('report.xlsx', self._get_dummy_zip({'word/document.xml': b'text'}), 'is not an Excel workbook')

    def test_a_workbook_that_unzips_past_the_limit_is_rejected(self):
        self.validator = file_post._FilePostValidator(max_unzipped_bytes=10)
        content = self._get_dummy_zip({file_post.WORKBOOK_ENTRY: b'12345', 'xl/worksheets/sheet1.xml': b'123456'})

        self._assert_rejected('report.xlsx', content, 'too large once unzipped')

    def _assert_rejected(self, filename, content, reason):
        files = {'file': self._get_dummy_upload(filename, content)}

        assert_that(self.validator.validate).raises(exceptions.InvalidInputError).when_called_with(files).contains(filename, reason)

    def _get_dummy_upload(self, filename, content):
        return datastructures.FileStorage(io.BytesIO(content), filename)

    def _get_dummy_workbook(self):
        content = io.BytesIO()
        openpyxl.Workbook().save(content)
        return content.getvalue()

    def _get_dummy_zip(self, entries):
        content = io.BytesIO()
        with zipfile.ZipFile(content, 'w') as archive:
            for name, data in entries.items():
                archive.writestr(name, data)
        return content.getvalue()


class TestFilePostHandler(unittest.TestCase):
    def setUp(self):
        self.storage = StorageDouble()
        self.handler = file_post._FilePostHandler(self.storage)

    def test_the_file_is_saved_under_its_lowercase_extension(self):
        upload = datastructures.FileStorage(io.BytesIO(b'content'), '../Report.XLSX')

        stored_file = self.handler.handle(upload)

        assert_that(self.storage.received).is_equal_to((b'content', '.xlsx'))
        assert_that(stored_file).is_equal_to(file_post.StoredFile('file-1', '../Report.XLSX', file_types.FileKind.EXCEL))

    def test_default_storage_is_real(self):
        assert_that(file_post._FilePostHandler()._storage).is_instance_of(storage.FileStorage)


class RequestDouble:
    path = '/api/files'

    def __init__(self, files):
        self.error = None
        self.max_content_length = None
        self._files = files

    @property
    def files(self):
        if self.error:
            raise self.error
        return self._files


class ValidatorDouble:
    def __init__(self):
        self.error = None
        self.received_files = None

    def validate(self, files):
        if self.error:
            raise self.error
        self.received_files = files


class HandlerDouble:
    def __init__(self):
        self.received_upload = None

    def handle(self, upload):
        self.received_upload = upload
        return file_post.StoredFile('file-1', 'photo.png', file_types.FileKind.IMAGE)


class StorageDouble:
    def __init__(self):
        self.received = None

    def save(self, content, extension):
        self.received = (content, extension)
        return 'file-1'


if __name__ == '__main__':
    unittest.main()
