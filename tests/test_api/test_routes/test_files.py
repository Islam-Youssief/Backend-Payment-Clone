import io
import unittest
import uuid

from assertpy import assert_that

import api.app as app_factory
import api.controllers.files.file_post as file_post


class TestFilesRoutes(unittest.TestCase):
    def setUp(self):
        self.client = app_factory.create_app('INFO', InMemoryConfig()).test_client()

    def test_upload_without_a_file_is_a_bad_request(self):
        response = self.client.post('/api/files', data={})

        assert_that(response.status_code).is_equal_to(400)
        assert_that(response.json['data']).is_equal_to({'name': 'file'})

    def test_upload_over_the_limit_is_too_large(self):
        content = io.BytesIO(bytes(file_post.MAX_UPLOAD_BYTES + 1))

        response = self.client.post('/api/files', data={'file': (content, 'photo.png')})

        assert_that(response.status_code).is_equal_to(413)
        assert_that(response.json['data']).is_equal_to({'max_bytes': file_post.MAX_UPLOAD_BYTES})

    def test_an_unknown_file_is_not_found(self):
        file_id = uuid.uuid4()
        for path in (f'/api/files/{file_id}/content', f'/api/files/{file_id}/preview'):
            with self.subTest(path=path):
                response = self.client.get(path)

                assert_that(response.status_code).is_equal_to(404)
                assert_that(response.json['data']).is_equal_to({'record_id': str(file_id)})


class InMemoryConfig:
    database_url = 'sqlite://'


if __name__ == '__main__':
    unittest.main()
