import http
import pathlib
import unittest

from assertpy import assert_that

import api.controllers.files.file_preview_get as file_preview_get
import api.core.exceptions as exceptions
import api.files.excel_preview as excel_preview
import api.files.storage as storage


class TestFilePreviewGetController(unittest.TestCase):
    def setUp(self):
        self.path = '/api/files/file-1/preview'
        self.handler = HandlerDouble()
        self.controller = file_preview_get.FilePreviewGetController(self, self.handler)

    def test_get_returns_the_rows_of_the_sheet(self):
        response, status_code = self.controller.get('file-1')

        assert_that(status_code).is_equal_to(http.HTTPStatus.OK)
        assert_that(response).is_equal_to({'sheet': 'Payments', 'rows': [['Name'], ['Ali']], 'truncated': True})
        assert_that(self.handler.received_id).is_equal_to('file-1')

    def test_each_error_has_its_own_status(self):
        for error, expected_status in (
            (exceptions.RecordNotFoundError('File <file-1> was not found', 'file-1'), http.HTTPStatus.NOT_FOUND),
            (exceptions.InvalidInputError('fileId', 'file-1'), http.HTTPStatus.BAD_REQUEST),
            (exceptions.UnreadableFileError('file-1'), http.HTTPStatus.UNPROCESSABLE_ENTITY),
        ):
            with self.subTest(error=error):
                self.handler.error = error

                response, status_code = self.controller.get('file-1')

                assert_that(status_code).is_equal_to(expected_status)
                assert_that(response['message']).is_equal_to(error.message)

    def test_default_handler_is_real(self):
        controller = file_preview_get.FilePreviewGetController(self)

        assert_that(controller._handler).is_instance_of(file_preview_get._FilePreviewGetHandler)


class TestFilePreviewGetHandler(unittest.TestCase):
    def setUp(self):
        self.storage = StorageDouble()
        self.preview = PreviewDouble()
        self.handler = file_preview_get._FilePreviewGetHandler(self.storage, self.preview)

    def test_the_stored_workbook_is_previewed(self):
        assert_that(self.handler.handle('file-1')).is_equal_to(self.preview.sheet)
        assert_that(self.storage.received_id).is_equal_to('file-1')
        assert_that(self.preview.received_path).is_equal_to(self.storage.path)

    def test_only_excel_files_have_a_preview(self):
        self.storage.path = pathlib.Path('file-1.pdf')

        assert_that(self.handler.handle).raises(exceptions.InvalidInputError).when_called_with('file-1').contains('not an Excel file')
        assert_that(self.preview.received_path).is_none()

    def test_default_collaborators_are_real(self):
        handler = file_preview_get._FilePreviewGetHandler()

        assert_that(handler._storage).is_instance_of(storage.FileStorage)
        assert_that(handler._preview_class).is_equal_to(excel_preview.ExcelPreview)


class HandlerDouble:
    def __init__(self):
        self.error = None
        self.received_id = None

    def handle(self, file_id):
        if self.error:
            raise self.error
        self.received_id = file_id
        return excel_preview.SheetPreview('Payments', [['Name'], ['Ali']], True)


class StorageDouble:
    def __init__(self):
        self.path = pathlib.Path('file-1.xlsx')
        self.received_id = None

    def find(self, file_id):
        self.received_id = file_id
        return self.path


class PreviewDouble:
    sheet = excel_preview.SheetPreview('Payments', [], False)

    def __init__(self):
        self.received_path = None

    def __call__(self, path):
        self.received_path = path
        return self

    def build(self):
        return self.sheet


if __name__ == '__main__':
    unittest.main()
