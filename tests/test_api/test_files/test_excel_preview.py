import datetime
import pathlib
import tempfile
import unittest
import zipfile

import openpyxl
import openpyxl.styles as styles
from assertpy import assert_that

import api.core.exceptions as exceptions
import api.files.excel_preview as excel_preview


class TestExcelPreview(unittest.TestCase):
    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.path = pathlib.Path(temporary_directory.name) / 'file-1.xlsx'

    def test_cells_are_returned_as_text_with_blanks_for_empty_ones(self):
        self._write_workbook([['Name', 'Amount', 'Date'], ['Ali', 20.5, datetime.date(2026, 12, 1)], ['Mona', None, None]])

        assert_that(self._build()).is_equal_to(excel_preview.SheetPreview(
            title='Payments',
            rows=[['Name', 'Amount', 'Date'], ['Ali', '20.5', '2026-12-01 00:00:00'], ['Mona', '', '']],
            truncated=False,
        ))

    def test_only_the_first_sheet_is_read(self):
        self._write_workbook([['first']], other_sheet_rows=[['second']])

        assert_that(self._build().rows).is_equal_to([['first']])

    def test_an_empty_sheet_has_no_columns(self):
        self._write_workbook([])

        preview = self._build()

        assert_that(preview.rows).is_empty()
        assert_that(preview.truncated).is_false()

    def test_blank_rows_are_kept_between_values_and_dropped_at_the_end(self):
        self._write_workbook([['Ali'], [None], ['Mona'], [None]])
        self._format_blank_cell('A6')

        assert_that(self._build().rows).is_equal_to([['Ali'], [''], ['Mona']])

    def test_a_sheet_at_the_limits_is_shown_whole(self):
        self._write_workbook(self._get_dummy_rows(excel_preview.MAX_ROWS, excel_preview.MAX_COLUMNS))

        preview = self._build()

        assert_that(preview.rows).is_length(excel_preview.MAX_ROWS)
        assert_that(preview.rows[0]).is_length(excel_preview.MAX_COLUMNS)
        assert_that(preview.truncated).is_false()

    def test_extra_rows_are_cut(self):
        self._write_workbook(self._get_dummy_rows(excel_preview.MAX_ROWS + 1, 1))

        preview = self._build()

        assert_that(preview.rows).is_length(excel_preview.MAX_ROWS)
        assert_that(preview.truncated).is_true()

    def test_extra_columns_are_cut(self):
        self._write_workbook(self._get_dummy_rows(1, excel_preview.MAX_COLUMNS + 1))

        preview = self._build()

        assert_that(preview.rows[0]).is_length(excel_preview.MAX_COLUMNS)
        assert_that(preview.truncated).is_true()

    def test_a_damaged_workbook_is_unreadable(self):
        for name, damage in (
            ('not a zip', self._write_text),
            ('missing parts', self._write_empty_archive),
            ('entity bomb', self._write_entity_bomb),
            ('no worksheet', self._write_chart_sheet_only),
            ('no workbook content type', self._write_without_workbook_type),
            ('unknown compression', self._write_unknown_compression),
        ):
            with self.subTest(name):
                damage()

                assert_that(self._build).raises(exceptions.UnreadableFileError).when_called_with().contains('file-1')

    def _build(self):
        return excel_preview.ExcelPreview(self.path).build()

    def _get_dummy_rows(self, rows, columns):
        return [[f'{row}-{column}' for column in range(columns)] for row in range(rows)]

    def _write_workbook(self, rows, other_sheet_rows=()):
        workbook = openpyxl.Workbook()
        workbook.active.title = 'Payments'
        for row in rows:
            workbook.active.append(row)
        other_sheet = workbook.create_sheet('Other')
        for row in other_sheet_rows:
            other_sheet.append(row)
        workbook.save(self.path)

    def _format_blank_cell(self, cell):
        workbook = openpyxl.load_workbook(self.path)
        workbook.active[cell].font = styles.Font(bold=True)
        workbook.save(self.path)

    def _write_text(self):
        self.path.write_bytes(b'plain text')

    def _write_empty_archive(self):
        with zipfile.ZipFile(self.path, 'w') as archive:
            archive.writestr('xl/workbook.xml', '')

    def _write_chart_sheet_only(self):
        workbook = openpyxl.Workbook()
        workbook.create_chartsheet('Chart')
        workbook.remove(workbook.worksheets[0])
        workbook.save(self.path)

    def _write_without_workbook_type(self):
        self._write_workbook([['Ali']])
        self._write_entries({**self._read_entries(), '[Content_Types].xml': b'<Types/>'})

    def _write_unknown_compression(self):
        self._write_workbook([['Ali']])
        unknown_method = 99
        method_offset = 10
        content = bytearray(self.path.read_bytes())
        entry_start = content.find(b'PK\x01\x02')
        while entry_start != -1:
            content[entry_start + method_offset] = unknown_method
            entry_start = content.find(b'PK\x01\x02', entry_start + 1)
        self.path.write_bytes(content)

    def _write_entity_bomb(self):
        self._write_workbook([['MARK']])
        entries = self._read_entries()
        nested = ''.join(f'<!ENTITY a{level} "{f"&a{level - 1};" * 10}">' for level in range(1, 10))
        doctype = f'<!DOCTYPE worksheet [<!ENTITY a0 "lol">{nested}]>'.encode()
        sheet = 'xl/worksheets/sheet1.xml'
        entries[sheet] = doctype + entries[sheet].replace(b'MARK', b'&a9;')
        self._write_entries(entries)

    def _read_entries(self):
        with zipfile.ZipFile(self.path) as archive:
            return {name: archive.read(name) for name in archive.namelist()}

    def _write_entries(self, entries):
        with zipfile.ZipFile(self.path, 'w') as archive:
            for name, content in entries.items():
                archive.writestr(name, content)


if __name__ == '__main__':
    unittest.main()
