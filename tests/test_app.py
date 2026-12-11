from app import (
    Category,
    Comment,
    Notification,
    StatusHistory,
    Ticket,
    User,
    db,
    classify,
    suggested_priority,
)


def login(client, email, password="password123"):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def make_ticket(app, author_email="user@test.local", assignee_email=None):
    with app.app_context():
        author = User.query.filter_by(email=author_email).first()
        assignee = (
            User.query.filter_by(email=assignee_email).first()
            if assignee_email
            else None
        )
        ticket = Ticket(
            title="Test ticket",
            description="A sufficiently detailed test description",
            author_id=author.id,
            assignee_id=assignee.id if assignee else None,
        )
        db.session.add(ticket)
        db.session.commit()
        return ticket.id


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok"}


def test_classification():
    assert classify("Не работает принтер") == "Оборудование"
    assert classify("Не могу подключиться к Wi-Fi") == "Сеть"
    assert classify("Нужен новый пароль") == "Доступы"
    assert classify("Вопрос по отпуску") == "Общие вопросы"


def test_priority():
    assert suggested_priority("Срочно, полная остановка сервиса") == "urgent"
    assert suggested_priority("Не работает приложение") == "high"
    assert suggested_priority("Подскажите, где найти инструкцию") == "normal"


def test_register_and_login(client):
    response = client.post(
        "/register",
        data={
            "name": "New User",
            "email": "new@test.local",
            "password": "password123",
            "confirm": "password123",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"New User" in response.data


def test_duplicate_registration_is_rejected(client, app):
    response = client.post(
        "/register",
        data={
            "name": "Duplicate",
            "email": "USER@test.local",
            "password": "password123",
            "confirm": "password123",
        },
        follow_redirects=True,
    )
    assert "уже существует".encode() in response.data
    with app.app_context():
        assert User.query.filter_by(email="user@test.local").count() == 1


def test_employee_can_create_ticket(client, app):
    login(client, "user@test.local")
    with app.app_context():
        category_id = Category.query.first().id
    response = client.post(
        "/tickets/new",
        data={
            "title": "Не работает сеть",
            "description": "Не удаётся подключиться к корпоративной сети",
            "category_id": category_id,
            "priority": "high",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "Заявка создана".encode() in response.data
    with app.app_context():
        ticket = Ticket.query.one()
        assert ticket.status == "new"
        assert StatusHistory.query.filter_by(ticket_id=ticket.id).count() == 1


def test_employee_cannot_open_another_ticket(client, app):
    ticket_id = make_ticket(app)
    login(client, "other@test.local")
    assert client.get(f"/tickets/{ticket_id}").status_code == 404


def test_specialist_can_change_status_and_author_gets_notification(client, app):
    ticket_id = make_ticket(app)
    login(client, "agent@test.local")
    response = client.post(
        f"/tickets/{ticket_id}/status",
        data={"status": "in_progress"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    with app.app_context():
        ticket = db.session.get(Ticket, ticket_id)
        assert ticket.status == "in_progress"
        assert StatusHistory.query.filter_by(ticket_id=ticket_id).count() == 1
        author = User.query.filter_by(email="user@test.local").one()
        assert Notification.query.filter_by(user_id=author.id, ticket_id=ticket_id).count() == 1


def test_specialist_cannot_change_ticket_assigned_to_another_specialist(client, app):
    ticket_id = make_ticket(app, assignee_email="admin@test.local")
    login(client, "agent@test.local")
    response = client.post(
        f"/tickets/{ticket_id}/status",
        data={"status": "closed"},
    )
    assert response.status_code == 404
    with app.app_context():
        assert db.session.get(Ticket, ticket_id).status == "new"


def test_specialist_can_comment_on_unassigned_ticket(client, app):
    ticket_id = make_ticket(app)
    login(client, "agent@test.local")
    response = client.post(
        f"/tickets/{ticket_id}/comment",
        data={"body": "Проверяю проблему"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    with app.app_context():
        assert Comment.query.filter_by(ticket_id=ticket_id).count() == 1


def test_employee_cannot_assign_ticket(client, app):
    ticket_id = make_ticket(app)
    login(client, "user@test.local")
    assert client.post(f"/tickets/{ticket_id}/assign", data={"assignee_id": "3"}).status_code == 403


def test_admin_route_forbidden_for_employee(client):
    login(client, "user@test.local")
    assert client.get("/admin").status_code == 403


def test_last_admin_cannot_demote_own_account(client, app):
    with app.app_context():
        admin_id = User.query.filter_by(email="admin@test.local").one().id
    login(client, "admin@test.local")
    response = client.post(
        f"/admin/users/{admin_id}/role",
        data={"role": "employee"},
        follow_redirects=True,
    )
    assert "собственной учётной записи".encode() in response.data
    with app.app_context():
        assert User.query.filter_by(role="admin").count() == 1
