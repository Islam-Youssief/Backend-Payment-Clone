import pathlib
import uuid

import api.core.config as configurations
import api.core.exceptions as exceptions
import api.files.file_types as file_types


class FileStorage:
    def __init__(self, directory=None):
        self._directory = pathlib.Path(directory or configurations.AppConfig().uploads_dir)

    def save(self, content: bytes, extension: str) -> str:
        file_id = str(uuid.uuid4())
        self._directory.mkdir(parents=True, exist_ok=True)
        self._path(file_id, extension).write_bytes(content)
        return file_id

    def find(self, file_id: uuid.UUID) -> pathlib.Path:
        for extension in file_types.FileTypes.BY_EXTENSION:
            path = self._path(file_id, extension)
            if path.is_file():
                return path
        raise exceptions.RecordNotFoundError(f'File <{file_id}> was not found', str(file_id))

    def _path(self, file_id, extension) -> pathlib.Path:
        return self._directory / f'{file_id}{extension}'
