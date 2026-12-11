import pytest

from app import Category, User, create_app, db


@pytest.fixture()
def app(tmp_path):
    database = tmp_path / "test.db"
    app = create_app(
        {
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database}",
            "SECRET_KEY": "test-secret",
        }
    )
    with app.app_context():
        db.create_all()
        db.session.add(Category(name="Сеть"))
        admin = User(name="Admin", email="admin@example.com", role="admin")
        admin.set_password("password123")
        employee = User(name="User", email="user@example.com", role="employee")
        employee.set_password("password123")
        specialist = User(name="Agent", email="agent@example.com", role="specialist")
        specialist.set_password("password123")
        other = User(name="Other", email="other@example.com", role="employee")
        other.set_password("password123")
        db.session.add_all([admin, employee, specialist, other])
        db.session.commit()
    yield app
    with app.app_context():
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()
