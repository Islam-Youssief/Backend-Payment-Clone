import http
import tempfile
import unittest

from assertpy import assert_that

import api.controllers.files.file_content_get as file_content_get
import api.core.exceptions as exceptions
import api.files.storage as storage


class TestFileContentGetController(unittest.TestCase):
    def setUp(self):
        self.path = '/api/files/file-1/content'
        self.handler = HandlerDouble()
        self.controller = file_content_get.FileContentGetController(self, self.handler)

    def test_get_returns_the_file_with_its_type_fixed(self):
        content, status_code, headers = self.controller.get('file-1')

        assert_that(content).is_equal_to(b'content')
        assert_that(status_code).is_equal_to(http.HTTPStatus.OK)
        assert_that(headers).is_equal_to({'Content-Type': 'application/pdf', 'X-Content-Type-Options': 'nosniff'})
        assert_that(self.handler.received_id).is_equal_to('file-1')

    def test_an_unknown_file_is_not_found(self):
        self.handler.error = exceptions.RecordNotFoundError('File <file-1> was not found', 'file-1')

        response, status_code = self.controller.get('file-1')

        assert_that(status_code).is_equal_to(http.HTTPStatus.NOT_FOUND)
        assert_that(response['path']).is_equal_to(self.path)
        assert_that(response['data']).is_equal_to({'record_id': 'file-1'})

    def test_default_handler_is_real(self):
        controller = file_content_get.FileContentGetController(self)

        assert_that(controller._handler).is_instance_of(file_content_get._FileContentGetHandler)


class TestFileContentGetHandler(unittest.TestCase):
    def test_the_type_comes_from_the_stored_extension(self):
        with tempfile.TemporaryDirectory() as directory:
            file_storage = storage.FileStorage(directory)
            file_id = file_storage.save(b'content', '.jpg')

            file_content = file_content_get._FileContentGetHandler(file_storage).handle(file_id)

        assert_that(file_content).is_equal_to(file_content_get.FileContent(b'content', 'image/jpeg'))

    def test_default_storage_is_real(self):
        assert_that(file_content_get._FileContentGetHandler()._storage).is_instance_of(storage.FileStorage)


class HandlerDouble:
    def __init__(self):
        self.error = None
        self.received_id = None

    def handle(self, file_id):
        if self.error:
            raise self.error
        self.received_id = file_id
        return file_content_get.FileContent(b'content', 'application/pdf')


if __name__ == '__main__':
    unittest.main()
