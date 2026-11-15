# Архитектура fake-dance-studio: слоистая, с несколькими точками входа

## Context
Сейчас: FastAPI-сервис (~500 строк), читает Google Calendar и отдаёт xlsx-отчёт. Один Postgres, одна таблица `configs`.
Скоро добавятся Telegram-бот и LangChain AI-ассистент. DDD — избыточно; выбираем простую слоистую архитектуру
("модульный монолит": один пакет, одна БД, несколько процессов-точек входа допустимы).

Главная проблема текущего кода для расширения: бизнес-логика размазана (лимит 7 дней и tz — в endpoint, классификация
аренда/занято — в `report.py`, OAuth — в endpoint, проверка токена — в domain), а use case привязан к FastAPI-зависимостям
(`get_get_report` ходит в БД внутри DI). Бот и AI-агент не смогут переиспользовать это без HTTP.

## Принцип
Точки входа (api / bot / ai) — тонкие адаптеры. Вся логика — в `services/`. Зависимости только вниз:

```
api, bot, ai-tools      (entrypoints: парсинг ввода, форматирование вывода)
        ↓
     services           (бизнес-правила, сценарии; не знают про FastAPI/Telegram)
        ↓
repositories, integrations   (БД, Google Calendar, LLM)
        ↓
   models, core         (ORM-модели, value objects, settings, db)
```
Правило: services не импортируют ничего из api/bot/ai. Без портов/интерфейсов — сервис принимает конкретные
репозиторий и клиент (для тестов подменяем моками/фейками).

## Целевая структура
```
src/fake_dance_studio/        # настоящий пакет (с __init__.py), убирает хаки с sys.path в alembic
  core/        settings.py, db.py (engine, SessionLocal, Base, session_scope())
  models/      ORM (Config, позже User, ChatMessage…) + простые dataclass Event/Lesson
  repositories/config.py
  integrations/google_calendar/{client.py, oauth.py}
  services/
    calendar_service.py   # получение событий, период, tz, лимит 7 дней
    report_service.py     # события → Lesson-классификация → xlsx
    google_auth_service.py# OAuth flow, refresh токена, статус (для /health)
  reports/xlsx_builder.py # бывший src/report.py, только рендер
  api/         app.py, deps.py, schemas.py, routers/{reports,google,health}.py, admin.py
  bot/         app.py (aiogram), handlers/, keyboards — вызывают services
  ai/          agent.py (LangChain/LangGraph), tools.py — tools = тонкие обёртки над services
  entrypoints: `python -m fake_dance_studio.api` / `.bot` (отдельные процессы, общая БД)
alembic/  tests/
```

## Ключевые решения
- **Сессия БД вне FastAPI**: `core.db.session_scope()` (async context manager) — его используют бот и AI;
  в FastAPI `get_session` — тонкая обёртка над ним.
- **Сервисы создаются в composition-функции** (`api/deps.py`, `bot/app.py`), I/O в конструкторах/DI не делаем —
  креды читаются лениво внутри метода сервиса.
- **Domain-dataclass `Config` и ORM `Config` слить** (одна модель), убрать двойное имя; `Event` оставить как value object.
- **AI-ассистент**: tools (`get_schedule`, `get_report`, `find_free_slots`…) вызывают services напрямую, не через HTTP.
  История чата/пользователи Telegram — новые таблицы в той же БД; при желании LangGraph Postgres-checkpointer в ней же.
- **Бот**: aiogram (async, как остальной стек), отдельный процесс; в docker-compose — сервисы `api`, `bot`, `postgres`.
- **Конфигурация**: один `Settings`; сервисы получают нужные значения параметрами, а не импортируют синглтон где попало.
- Допускаем осознанно: общая БД между процессами, нет очередей/событий, нет интерфейсов-портов, нет DDD-агрегатов.

## Порядок миграции (малыми шагами)
1. Исправить баги/гигиену: `alembic/env.py` (импорты), `KeyError` на `nextPageToken`, передача `time_max` в API,
   refresh токена, одна `Aiogoogle`-сессия на запрос, убрать пустой `admin.py`/неиспользуемый `markdown`, README, Dockerfile.
2. Оформить пакет `fake_dance_studio`, переименовать `persistance`→`repositories`/`core`, перенести файлы без смены логики.
3. Вынести логику из endpoint'ов в `services/` (период+tz+лимит, OAuth, health), `GetReport` → `ReportService`.
4. Добавить `session_scope()` и тесты на services (классификация аренда/занято, период, группировка).
5. Добавить `bot/` (первая команда — `/report` через `ReportService`).
6. Добавить `ai/` (tools поверх services, агент, хранение истории).

## Verification
- После шагов 1–3: `uv run alembic upgrade head`, `uv run fastapi dev`, `GET /health`, `GET /reports?start=…&end=…` —
  xlsx идентичен прежнему; `uv run pytest` для services.
- Бот/AI: запуск процесса, команда в Telegram возвращает тот же отчёт, что и API.
