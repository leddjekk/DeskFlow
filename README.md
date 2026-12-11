# DeskFlow

DeskFlow — веб-система управления внутренними заявками организации. Сотрудники регистрируют обращения, специалисты назначают исполнителей и меняют статусы, администратор управляет пользователями и категориями.

## Возможности

- Регистрация, вход и выход; пароли хранятся в виде хешей.
- Роли сотрудника, специалиста и администратора с серверной проверкой доступа.
- Создание заявок, очередь специалиста, назначение исполнителя.
- Статусы и история изменений, комментарии и внутренние уведомления.
- Поиск по теме/описанию и фильтрация по статусу.
- Администрирование категорий и ролей; защита от удаления последнего администратора.
- Локальная эвристическая классификация и подсказка приоритета (не ML-модель).
- PostgreSQL в Docker Compose, SQLite для локальных тестов.
- CSRF-защита, Alembic-миграции, health endpoint.

## Быстрый запуск через Docker

Нужны Docker Engine и Docker Compose plugin.

```bash
cp .env.example .env
# Сгенерируйте SECRET_KEY:
python -c "import secrets; print(secrets.token_urlsafe(48))"
# Укажите уникальные SECRET_KEY, POSTGRES_PASSWORD и BOOTSTRAP_ADMIN_PASSWORD
# Пароль администратора должен быть не короче 12 символов.
docker compose up --build -d
docker compose ps
```

Откройте http://127.0.0.1:5000/ . Проверка доступности: http://127.0.0.1:5000/health .

Первый администратор: `admin@deskflow.local`, пароль задаётся через `BOOTSTRAP_ADMIN_PASSWORD` при первом запуске. Приложение не использует встроенный пароль по умолчанию. Не публикуйте `.env` и не добавляйте его в Git.

## Локальная разработка

Требуется Python 3.13.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
```

Задайте секреты в окружении. Для PowerShell:

```powershell
$env:SECRET_KEY = "replace-with-a-long-random-secret"
$env:BOOTSTRAP_ADMIN_PASSWORD = "replace-with-12-or-more-characters"
```

Для macOS/Linux:

```bash
export SECRET_KEY="replace-with-a-long-random-secret"
export BOOTSTRAP_ADMIN_PASSWORD="replace-with-12-or-more-characters"
```

Инициализация SQLite и запуск:

```bash
flask --app app db upgrade
flask --app app seed-db
flask --app app run
```

Приложение будет доступно по адресу http://127.0.0.1:5000.

## Миграции

После изменения моделей:

```bash
flask --app app db migrate -m "short description"
flask --app app db upgrade
```

Для чистой локальной базы `flask --app app db upgrade` применяет начальную миграцию. Команда `flask --app app init-db` оставлена как упрощённый вариант создания схемы для локальной разработки; в Docker применяется Alembic.

## Проверки качества

```bash
pytest -q
ruff check app.py tests migrations
ruff format --check app.py tests migrations
bandit -q -r app.py migrations
pip-audit
```

## Структура репозитория

```text
.gitverse/workflows/   CI и релизная сборка
migrations/            Alembic-миграции
static/                CSS
templates/              Jinja2 HTML
 tests/                 unit- и интеграционные тесты
docs/                   документация этапов 1–10 и журнал промптов
app.py                  Flask-приложение
SPEC.md                 спецификация и критерии готовности
Dockerfile              образ приложения
compose.yaml            приложение + PostgreSQL
```

## CI/CD

Workflow для GitVerse находится в `.gitverse/workflows/`. CI запускается на push и pull request, проверяет стиль, тесты, зависимости и собирает Docker-образ. Release workflow срабатывает на тег `v*` и собирает версионированный образ. Для фактического запуска необходимо загрузить репозиторий в GitVerse и включить CI/CD в настройках проекта. Публикация образа в registry не настроена.

## Ограничения MVP

Нет внешних email/SMS-уведомлений, файловых вложений, SLA-таймеров, SSO, полноценной аналитики, ML-классификатора и браузерных E2E-тестов. Перед эксплуатацией в организации необходимы аудит безопасности, HTTPS reverse proxy, политика резервного копирования и управление секретами.

Подробное описание — `SPEC.md` и `docs/`. Статус фактических проверок и известные ограничения приведены в `docs/06-testing.md`, `docs/07-ci.md`, `docs/08-cd.md` и `docs/10-support.md`.
