# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Обзор

FastAPI-сервис, который читает Google Calendar, классифицирует события в занятия (аренда / занято) и отдаёт xlsx-отчёт. Postgres хранит одну таблицу `configs` (Google OAuth-креды). Планируются дополнительные точки входа: Telegram-бот (aiogram) и AI-ассистент на LangChain. В `docs/architecture.md` описаны целевая архитектура и план миграции.

## Команды

Используется `uv` (Python >=3.12). Тестов и конфигурации линтера пока нет (есть `.ruff_cache`, значит ruff запускали вручную).

- Установка зависимостей: `uv sync`
- БД: `docker compose up -d postgres` (порт хоста 6985; читает `.env`)
- Миграции: `uv run alembic upgrade head`; новая миграция: `uv run alembic revision --autogenerate -m "msg"`
- Dev-сервер: `uv run fastapi dev` (entrypoint `src.api.app:app` задан в `pyproject.toml`)

`.env` (в .gitignore) должен содержать все поля из `src/core/settings.py`: `SECRET_KEY`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `CALENDAR_ID`, `POSTGRES_*`, `GROQ_API_KEY`, `GROQ_MODEL`, `WORK_START`/`WORK_END` (`ЧЧ:ММ`), опционально `TZ_NAME` (по умолчанию Europe/Moscow). Settings создаётся при импорте, поэтому импорт чего-либо из `src.core.settings` без `.env` падает.

## Архитектура

Слоистая; зависимости направлены только вниз, `services/` никогда не импортируют из `api/` (и будущих `bot/`, `ai/`):

`api` (тонкие адаптеры) → `services` (бизнес-правила) → `repositories` / `integrations` (БД, Google Calendar) → `domain` / `models` / `core` (доменные dataclass-ы, ORM, settings, db)

- Корень пакета — `src` (импорты вида `from src.x import ...`). `docs/architecture.md` описывает будущее переименование в `fake_dance_studio`; в коде этого пока нет.
- Сборка зависимостей происходит в `src/api/deps.py`: `get_report_service` загружает сохранённые Google-креды через `ConfigRepo`, создаёт `GoogleCalendarAPI` (с колбэком `on_creds_refreshed`, который сохраняет обновлённые токены обратно через репозиторий) и связывает его с `Report` (xlsx-билдер) в `ReportService`.
- Роутеры лежат в `src/api/routers/` (`reports`, `google` — OAuth-флоу, `health`), собираются в `routers/__init__.py`. Админка на starlette-admin монтируется в `src/api/app.py`.
- Сервисы получают конкретные зависимости (без портов/интерфейсов); в тестах предполагается подмена моками/фейками.
- `src/domain/` — доменные dataclass-ы (`Config`, `Event`, `Lesson`), без зависимости от SQLAlchemy; `src/models/` — только ORM (`ConfigORM`). Репозиторий конвертирует ORM в доменный `Config`. Миграции Alembic — в `alembic/versions/`.
