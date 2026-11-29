import io
from collections import defaultdict
from datetime import date

import xlsxwriter
from xlsxwriter.format import Format
from xlsxwriter.worksheet import Worksheet

from src.domain import Lesson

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
    def __init__(
        self,
        color_mapper: dict[int, str] | None = None,
        groups: list[str] | None = None,
    ) -> None:
        self._mapper = {**(color_mapper or {}), None: STUDIO_NAME}
        self._groups = [RENTAL_CAPTION, BUSY_CAPTION]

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
            result[teacher].setdefault(event.start.date(), []).append(event)
        sorted_keys = sorted(result.keys(), key=lambda k: (k != STUDIO_NAME, k))
        return {k: result[k] for k in sorted_keys}

    @staticmethod
    def _write_lesson(ws: Worksheet, row: int, col: int, lesson: Lesson, fmt: Format) -> None:
        ws.write_rich_string(row, col, fmt, f'{lesson.start:%H:%M}', f' ({lesson.duration_pretty}) ', lesson.summary)

    def _write_day(self, ws: Worksheet, row: int, col: int, lessons: list[Lesson], fmt: Format) -> int:
        """Пишет уроки дня разделяя их на блоки по условным группам. Возвращает первую свободную строку."""

        classified: dict[str | None, list[Lesson]] = defaultdict(list)
        for lesson in lessons:
            key = self._classify(lesson)
            classified[key].append(lesson)

        for lesson in classified.get(None, []):
            self._write_lesson(ws, row, col, lesson, fmt)
            row += 1
        for group_name in self._groups:
            group_lessons = classified.get(group_name)
            if not group_lessons:
                continue
            row += 1
            ws.write(row, col, group_name, fmt)
            row += 1
            for lesson in group_lessons:
                self._write_lesson(ws, row, col, lesson, fmt)
                row += 1

        return row

    def _classify(self, lesson: Lesson) -> str | None:
        text = lesson.full_description
        for group in self._groups:
            if group.lower() in text.lower():
                return group
        return None
