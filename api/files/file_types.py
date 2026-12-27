import dataclasses
import pathlib


class FileKind:
    IMAGE = 'image'
    PDF = 'pdf'
    EXCEL = 'excel'


@dataclasses.dataclass(frozen=True)
class FileType:
    kind: str
    mimetype: str
    signature: bytes


JPEG = FileType(FileKind.IMAGE, 'image/jpeg', b'\xff\xd8\xff')
PNG = FileType(FileKind.IMAGE, 'image/png', b'\x89PNG\r\n\x1a\n')
PDF = FileType(FileKind.PDF, 'application/pdf', b'%PDF-')
XLSX = FileType(FileKind.EXCEL, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', b'PK\x03\x04')


class FileTypes:
    BY_EXTENSION = {'.jpg': JPEG, '.jpeg': JPEG, '.png': PNG, '.pdf': PDF, '.xlsx': XLSX}

    @staticmethod
    def extension_of(filename: str) -> str:
        return pathlib.PurePath(filename).suffix.lower()
