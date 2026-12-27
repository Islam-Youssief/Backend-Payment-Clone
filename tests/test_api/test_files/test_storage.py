import pathlib
import tempfile
import unittest
import uuid

from assertpy import assert_that

import api.core.config as configurations
import api.core.exceptions as exceptions
import api.files.storage as storage


class TestFileStorage(unittest.TestCase):
    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.directory = pathlib.Path(temporary_directory.name) / 'uploads'
        self.storage = storage.FileStorage(self.directory)

    def test_a_saved_file_is_found_by_its_id(self):
        file_id = self.storage.save(b'content', '.pdf')

        path = self.storage.find(uuid.UUID(file_id))

        assert_that(path).is_equal_to(self.directory / f'{file_id}.pdf')
        assert_that(path.read_bytes()).is_equal_to(b'content')

    def test_the_same_content_is_saved_under_different_ids(self):
        assert_that(self.storage.save(b'content', '.pdf')).is_not_equal_to(self.storage.save(b'content', '.pdf'))

    def test_an_unknown_id_is_not_found(self):
        file_id = uuid.uuid4()

        assert_that(self.storage.find).raises(exceptions.RecordNotFoundError).when_called_with(file_id).contains(str(file_id))

    def test_default_directory_comes_from_the_config(self):
        assert_that(storage.FileStorage()._directory).is_equal_to(pathlib.Path(configurations.AppConfig().uploads_dir))


if __name__ == '__main__':
    unittest.main()
