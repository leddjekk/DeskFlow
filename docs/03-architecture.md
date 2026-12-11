# 3. Архитектура и техническое проектирование

## Стек

Python 3.13, Flask, Flask-SQLAlchemy, SQLAlchemy, PostgreSQL, HTML/CSS/JavaScript, Flask-Login, Flask-WTF, pytest, Ruff, Bandit, Docker Compose.

## Архитектурное решение

Выбран модульный монолит: один Flask-процесс и одна реляционная БД. Для учебного масштаба это проще в разработке и развёртывании, чем микросервисы. В `app.py` сосредоточен MVP; при расширении модели, формы, маршруты и сервисную логику следует разделить по пакетам.

## Компоненты

```mermaid
flowchart LR
  U[Браузер пользователя] -->|HTTP + HTML forms| W[Flask routes]
  W --> A[Авторизация и роли]
  W --> S[Логика заявок]
  S --> M[SQLAlchemy models]
  A --> M
  M --> P[(PostgreSQL)]
```

## Основные сущности БД

- User: имя, email, хеш пароля, роль, дата создания.
- Category: название категории.
- Ticket: тема, описание, статус, приоритет, автор, исполнитель, категория, даты.
- Comment: текст, заявка, автор, дата.
- StatusHistory: заявка, пользователь, старый/новый статус, дата.
- Notification: получатель, заявка, сообщение, прочитано, дата.

```mermaid
erDiagram
  USER ||--o{ TICKET : authors
  USER ||--o{ TICKET : assigned
  CATEGORY ||--o{ TICKET : categorizes
  TICKET ||--o{ COMMENT : has
  USER ||--o{ COMMENT : writes
  TICKET ||--o{ STATUS_HISTORY : records
  USER ||--o{ STATUS_HISTORY : changes
  USER ||--o{ NOTIFICATION : receives
  TICKET ||--o{ NOTIFICATION : triggers
```

## Поток создания заявки

```mermaid
sequenceDiagram
  actor Employee
  participant Browser
  participant Flask
  participant DB
  Employee->>Browser: Заполняет форму
  Browser->>Flask: POST /tickets/new + CSRF
  Flask->>Flask: Проверка входных данных и роли
  Flask->>DB: INSERT ticket + history + notifications
  DB-->>Flask: Commit
  Flask-->>Browser: Redirect на карточку заявки
```

## Безопасность и ADR

- ADR-001: модульный монолит вместо микросервисов — меньше эксплуатационной сложности.
- ADR-002: PostgreSQL как основная БД — транзакции и связи; SQLite — для быстрых тестов.
- ADR-003: Flask-Login и серверные декораторы ролей — единая точка проверки доступа.
- ADR-005: Flask-Migrate/Alembic — схема БД изменяется версионируемыми миграциями, а не только `create_all`.
- ADR-004: эвристическая классификация — детерминированная работа без внешнего API и секретов.

Для контейнерного и стандартного локального запуска используется Flask-Migrate/Alembic. Начальная версия схемы находится в `migrations/versions/0001_initial_schema.py`. `create_all` оставлен только в команде `init-db` как упрощённый путь локальной разработки и в тестовой фикстуре.
