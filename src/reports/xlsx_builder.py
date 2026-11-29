import io
from collections import defaultdict
from datetime import date

import xlsxwriter
from xlsxwriter.format import Format
from xlsxwriter.worksheet import Worksheet

from src.domain import Lesson, Lesson

WEEKDAYS = ('ПН', 'ВТ', 'СР', 'ЧТ', 'ПТ', 'СБ', 'ВС')
STUDIO_NAME = 'Студия'
RENTAL_CAPTION = 'Аренда'
BUSY_CAPTION = 'Занят'

COLUMN_WIDTH = 40
COLUMN_STEP = 2  # между днями одного преподавателя оставляем пустую колонку
ROW_GAP = 2  # пустые строки между блоками


def _pretty_day(d: date) -> str:
    return f'{WEEKDAYS[d.weekday()]} {d:%d.%m}'


class Report:
    def __init__(self, color_mapper: dict[int, str] | None = None) -> None:
        self._mapper = {**(color_mapper or {}), None: STUDIO_NAME}

    def make_xlsx(self, events: list[Lesson]) -> bytes:
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet()

        caption_fmt = workbook.add_format({'bold': True, 'font_size': 16})
        day_fmt = workbook.add_format({'bold': True, 'font_size': 12})
        hour_fmt = workbook.add_format({'bold': True})

        row = 0
        columns: set[int] = set()
        for teacher, days in self._group_events(events).items():
            worksheet.write(row, 0, teacher, caption_fmt)
            row += ROW_GAP
            bottom = row + 1  # даже у преподавателя без дней блок занимает строку
            for index, (day, lessons) in enumerate(days.items()):
                col = index * COLUMN_STEP
                columns.add(col)
                worksheet.write(row, col, _pretty_day(day), day_fmt)
                bottom = max(bottom, self._write_day(worksheet, row + 1, col, lessons, hour_fmt))
            row = bottom + ROW_GAP

        for col in sorted(columns):
            worksheet.set_column(col, col, COLUMN_WIDTH)
        workbook.close()
        return output.getvalue()

    def _teacher_name(self, color_id: int | None) -> str:
        return self._mapper.get(color_id) or f'Преподаватель #{color_id}'

    def _group_events(self, events: list[Lesson]) -> dict[str, dict[date, list[Lesson]]]:
        result: dict[str, dict[date, list[Lesson]]] = defaultdict(dict)
        for event in events:
            teacher = self._teacher_name(event.colorId)
            result[teacher].setdefault(event.start.date(), []).append(Lesson.from_event(event))
        return result

    @staticmethod
    def _write_lesson(ws: Worksheet, row: int, col: int, lesson: Lesson, fmt: Format) -> None:
        ws.write_rich_string(row, col, fmt, f'{lesson.start:%H:%M}', lesson.description)

    def _write_day(self, ws: Worksheet, row: int, col: int, lessons: list[Lesson], fmt: Format) -> int:
        """Пишет уроки дня, затем блоки «Аренда» и «Занят». Возвращает первую свободную строку."""
        busy = [lesson for lesson in lessons if lesson.is_busy]
        rentals = [lesson for lesson in lessons if lesson.is_rental and not lesson.is_busy]
        regular = [lesson for lesson in lessons if not lesson.is_busy and not lesson.is_rental]

        for lesson in regular:
            self._write_lesson(ws, row, col, lesson, fmt)
            row += 1
        for caption, group in ((RENTAL_CAPTION, rentals), (BUSY_CAPTION, busy)):
            if not group:
                continue
            row += 1
            ws.write(row, col, caption, fmt)
            row += 1
            for lesson in group:
                self._write_lesson(ws, row, col, lesson, fmt)
                row += 1
        return row
