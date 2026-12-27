import contextlib
import dataclasses
import lzma
import xml.etree.ElementTree as element_tree
import zipfile
import zlib

import openpyxl
import openpyxl.utils.exceptions as openpyxl_exceptions

import api.core.exceptions as exceptions


MAX_ROWS = 100
MAX_COLUMNS = 30
UNREADABLE_WORKBOOK_ERRORS = (
    openpyxl_exceptions.InvalidFileException, zipfile.BadZipFile, zlib.error, lzma.LZMAError, element_tree.ParseError,
    AttributeError, EOFError, LookupError, OSError, RuntimeError, TypeError, ValueError,
)


@dataclasses.dataclass(frozen=True)
class SheetPreview:
    title: str
    rows: list[list[str]]
    truncated: bool


class ExcelPreview:
    def __init__(self, path):
        self._path = path

    def build(self) -> SheetPreview:
        try:
            title, rows = self._read_first_sheet()
        except UNREADABLE_WORKBOOK_ERRORS as error:
            raise exceptions.UnreadableFileError(self._path.stem) from error
        used_width = self._used_width(rows)
        width = min(used_width, MAX_COLUMNS)
        truncated = len(rows) > MAX_ROWS or used_width > MAX_COLUMNS
        shown_rows = self._without_trailing_blanks(rows[:MAX_ROWS])
        return SheetPreview(title, [self._to_text(row[:width]) for row in shown_rows], truncated)

    def _read_first_sheet(self) -> tuple[str, list[tuple]]:
        with contextlib.closing(openpyxl.load_workbook(self._path, read_only=True, data_only=True)) as workbook:
            sheet = workbook.worksheets[0]
            # One extra row and column show whether the preview leaves something out.
            return sheet.title, list(sheet.iter_rows(max_row=MAX_ROWS + 1, max_col=MAX_COLUMNS + 1, values_only=True))

    def _used_width(self, rows) -> int:
        return max((column for row in rows for column, value in enumerate(row, start=1) if value is not None), default=0)

    def _without_trailing_blanks(self, rows) -> list[tuple]:
        used_height = max((number for number, row in enumerate(rows, start=1) if any(value is not None for value in row)), default=0)
        return rows[:used_height]

    def _to_text(self, row) -> list[str]:
        return ['' if value is None else str(value) for value in row]
