import os
import secrets
from datetime import UTC, datetime
from functools import wraps

from flask import Flask, abort, flash, redirect, render_template, request, url_for
from flask_login import LoginManager, UserMixin, current_user, login_required, login_user, logout_user
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash
from wtforms import PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "login"
csrf = CSRFProtect()
migrate = Migrate()

STATUSES = [
    ("new", "Новая"),
    ("assigned", "Назначена"),
    ("in_progress", "В работе"),
    ("waiting", "Ожидает ответа"),
    ("resolved", "Решена"),
    ("closed", "Закрыта"),
]
PRIORITIES = [("low", "Низкий"), ("normal", "Обычный"), ("high", "Высокий"), ("urgent", "Срочный")]
ROLES = [("employee", "Сотрудник"), ("specialist", "Специалист"), ("admin", "Администратор")]


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="employee")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)
    tickets = db.relationship("Ticket", back_populates="author", foreign_keys="Ticket.author_id")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)


class Ticket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="new", index=True)
    priority = db.Column(db.String(20), nullable=False, default="normal", index=True)
    author_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    assignee_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    category_id = db.Column(db.Integer, db.ForeignKey("category.id"))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at = db.Column(
        db.DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False
    )
    author = db.relationship("User", back_populates="tickets", foreign_keys=[author_id])
    assignee = db.relationship("User", foreign_keys=[assignee_id])
    category = db.relationship("Category")
    comments = db.relationship(
        "Comment", back_populates="ticket", cascade="all, delete-orphan", order_by="Comment.created_at"
    )
    history = db.relationship(
        "StatusHistory", back_populates="ticket", cascade="all, delete-orphan", order_by="StatusHistory.created_at"
    )


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.Text, nullable=False)
    ticket_id = db.Column(db.Integer, db.ForeignKey("ticket.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)
    ticket = db.relationship("Ticket", back_populates="comments")
    user = db.relationship("User")


class StatusHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("ticket.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    old_status = db.Column(db.String(20))
    new_status = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)
    ticket = db.relationship("Ticket", back_populates="history")
    user = db.relationship("User")


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    ticket_id = db.Column(db.Integer, db.ForeignKey("ticket.id"), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)
    user = db.relationship("User")
    ticket = db.relationship("Ticket")


class RegisterForm(FlaskForm):
    name = StringField("Имя", validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Пароль", validators=[DataRequired(), Length(min=8)])
    confirm = PasswordField("Повторите пароль", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Создать аккаунт")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Пароль", validators=[DataRequired()])
    submit = SubmitField("Войти")


class TicketForm(FlaskForm):
    title = StringField("Тема", validators=[DataRequired(), Length(min=4, max=180)])
    description = TextAreaField("Описание", validators=[DataRequired(), Length(min=10, max=10000)])
    category_id = SelectField("Категория", coerce=int, validators=[DataRequired()])
    priority = SelectField("Приоритет", choices=PRIORITIES, default="normal")
    submit = SubmitField("Сохранить заявку")


class CommentForm(FlaskForm):
    body = TextAreaField("Комментарий", validators=[DataRequired(), Length(min=2, max=5000)])
    submit = SubmitField("Отправить")


class StatusForm(FlaskForm):
    status = SelectField("Статус", choices=STATUSES)
    submit = SubmitField("Обновить статус")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return fn(*args, **kwargs)

        return wrapped

    return decorator


def classify(text):
    value = text.lower()
    rules = {
        "Доступы": ["пароль", "доступ", "учётн", "учетн", "аккаунт"],
        "Оборудование": ["принтер", "монитор", "клавиатур", "мыш", "ноутбук", "компьютер"],
        "Программное обеспечение": ["программ", "ошибка", "установ", "приложен", "сбой"],
        "Сеть": ["интернет", "сеть", "wi-fi", "wifi", "подключен"],
    }
    for category, words in rules.items():
        if any(word in value for word in words):
            return category
    return "Общие вопросы"


def suggested_priority(text):
    value = text.lower()
    if any(w in value for w in ["не работает у всех", "срочно", "полная остановка", "утечка", "взлом"]):
        return "urgent"
    if any(w in value for w in ["не работает", "невозможно", "блокирует", "критическ"]):
        return "high"
    return "normal"


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///deskflow.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        REMEMBER_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true",
    )
    if test_config:
        app.config.update(test_config)
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    migrate.init_app(app, db)

    @app.context_processor
    def inject_globals():
        return {"STATUSES": STATUSES, "PRIORITIES": PRIORITIES, "ROLES": ROLES}

    @app.get("/")
    def index():
        return redirect(url_for("dashboard")) if current_user.is_authenticated else redirect(url_for("login"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        form = RegisterForm()
        if form.validate_on_submit():
            if User.query.filter_by(email=form.email.data.lower()).first():
                flash("Пользователь с таким email уже существует.", "error")
            else:
                user = User(name=form.name.data.strip(), email=form.email.data.lower(), role="employee")
                user.set_password(form.password.data)
                db.session.add(user)
                db.session.commit()
                login_user(user)
                flash("Аккаунт создан.", "success")
                return redirect(url_for("dashboard"))
        return render_template("auth.html", form=form, mode="register")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(email=form.email.data.lower()).first()
            if user and user.check_password(form.password.data):
                login_user(user)
                return redirect(url_for("dashboard"))
            flash("Неверный email или пароль.", "error")
        return render_template("auth.html", form=form, mode="login")

    @app.post("/logout")
    @login_required
    def logout():
        logout_user()
        return redirect(url_for("login"))

    @app.get("/dashboard")
    @login_required
    def dashboard():
        q = Ticket.query
        if current_user.role == "employee":
            q = q.filter_by(author_id=current_user.id)
        elif current_user.role == "specialist":
            q = q.filter(db.or_(Ticket.assignee_id == current_user.id, Ticket.assignee_id.is_(None)))
        tickets = q.order_by(Ticket.updated_at.desc()).limit(8).all()
        allq = Ticket.query if current_user.role != "employee" else Ticket.query.filter_by(author_id=current_user.id)
        stats = {
            "total": allq.count(),
            "open": allq.filter(Ticket.status.notin_(["resolved", "closed"])).count(),
            "resolved": allq.filter(Ticket.status.in_(["resolved", "closed"])).count(),
        }
        return render_template("dashboard.html", tickets=tickets, stats=stats)

    @app.route("/tickets/new", methods=["GET", "POST"])
    @login_required
    def ticket_new():
        form = TicketForm()
        form.category_id.choices = [(c.id, c.name) for c in Category.query.order_by(Category.name).all()]
        if form.validate_on_submit():
            if not form.category_id.data:
                flash("Нет доступных категорий. Обратитесь к администратору.", "error")
                return render_template("ticket_form.html", form=form, heading="Новая заявка")
            ticket_text = f"{form.title.data} {form.description.data}"
            priority = form.priority.data
            if priority == "normal" and suggested_priority(ticket_text) in ("high", "urgent"):
                priority = suggested_priority(ticket_text)
            inferred = Category.query.filter_by(name=classify(ticket_text)).first()
            category_id = inferred.id if inferred else form.category_id.data
            ticket = Ticket(
                title=form.title.data.strip(),
                description=form.description.data.strip(),
                category_id=category_id,
                priority=priority,
                author_id=current_user.id,
            )
            db.session.add(ticket)
            db.session.flush()
            db.session.add(
                StatusHistory(ticket_id=ticket.id, user_id=current_user.id, old_status=None, new_status="new")
            )
            for recipient in User.query.filter(User.role.in_(["admin", "specialist"])).all():
                if recipient.id != current_user.id:
                    db.session.add(
                        Notification(user_id=recipient.id, ticket_id=ticket.id, message=f"Новая заявка: {ticket.title}")
                    )
            db.session.commit()
            flash("Заявка создана.", "success")
            return redirect(url_for("ticket_detail", ticket_id=ticket.id))
        return render_template("ticket_form.html", form=form, heading="Новая заявка")

    def visible_ticket(ticket):
        return (
            current_user.role == "admin"
            or ticket.author_id == current_user.id
            or ticket.assignee_id == current_user.id
            or (current_user.role == "specialist" and ticket.assignee_id is None)
        )

    @app.get("/tickets/<int:ticket_id>")
    @login_required
    def ticket_detail(ticket_id):
        ticket = db.get_or_404(Ticket, ticket_id)
        if not visible_ticket(ticket):
            abort(404)
        comment_form = CommentForm()
        status_form = StatusForm()
        status_form.status.data = ticket.status
        specialists = User.query.filter(User.role.in_(["specialist", "admin"])).order_by(User.name).all()
        return render_template(
            "ticket_detail.html",
            ticket=ticket,
            comment_form=comment_form,
            status_form=status_form,
            specialists=specialists,
        )

    @app.post("/tickets/<int:ticket_id>/comment")
    @login_required
    def ticket_comment(ticket_id):
        ticket = db.get_or_404(Ticket, ticket_id)
        if not visible_ticket(ticket):
            abort(404)
        form = CommentForm()
        if form.validate_on_submit():
            db.session.add(Comment(body=form.body.data.strip(), ticket_id=ticket.id, user_id=current_user.id))
            recipient = ticket.author_id if current_user.id != ticket.author_id else ticket.assignee_id
            if recipient and recipient != current_user.id:
                db.session.add(
                    Notification(
                        user_id=recipient, ticket_id=ticket.id, message=f"Новый комментарий к заявке «{ticket.title}»"
                    )
                )
            db.session.commit()
            flash("Комментарий добавлен.", "success")
        return redirect(url_for("ticket_detail", ticket_id=ticket.id))

    @app.post("/tickets/<int:ticket_id>/status")
    @role_required("specialist", "admin")
    def ticket_status(ticket_id):
        ticket = db.get_or_404(Ticket, ticket_id)
        if not visible_ticket(ticket):
            abort(404)
        form = StatusForm()
        if form.validate_on_submit():
            old = ticket.status
            ticket.status = form.status.data
            if old != ticket.status:
                db.session.add(
                    StatusHistory(
                        ticket_id=ticket.id, user_id=current_user.id, old_status=old, new_status=ticket.status
                    )
                )
                if ticket.author_id != current_user.id:
                    db.session.add(
                        Notification(
                            user_id=ticket.author_id,
                            ticket_id=ticket.id,
                            message=f"Статус заявки «{ticket.title}» изменён: {dict(STATUSES).get(ticket.status)}",
                        )
                    )
            db.session.commit()
            flash("Статус обновлён.", "success")
        return redirect(url_for("ticket_detail", ticket_id=ticket.id))

    @app.post("/tickets/<int:ticket_id>/assign")
    @role_required("specialist", "admin")
    def ticket_assign(ticket_id):
        ticket = db.get_or_404(Ticket, ticket_id)
        if not visible_ticket(ticket):
            abort(404)
        assignee_id = request.form.get("assignee_id", type=int)
        assignee = db.session.get(User, assignee_id) if assignee_id else None
        if assignee and assignee.role not in ("specialist", "admin"):
            abort(400)
        previous_assignee_id = ticket.assignee_id
        ticket.assignee = assignee
        if assignee and assignee.id != previous_assignee_id and assignee.id != current_user.id:
            db.session.add(
                Notification(user_id=assignee.id, ticket_id=ticket.id, message=f"Вам назначена заявка «{ticket.title}»")
            )
        db.session.commit()
        flash("Исполнитель обновлён.", "success")
        return redirect(url_for("ticket_detail", ticket_id=ticket.id))

    @app.get("/tickets")
    @login_required
    def tickets():
        q = Ticket.query
        if current_user.role == "employee":
            q = q.filter_by(author_id=current_user.id)
        elif current_user.role == "specialist":
            q = q.filter(db.or_(Ticket.assignee_id == current_user.id, Ticket.assignee_id.is_(None)))
        status = request.args.get("status")
        search = request.args.get("q", "").strip()
        if status in dict(STATUSES):
            q = q.filter_by(status=status)
        if search:
            q = q.filter(db.or_(Ticket.title.ilike(f"%{search}%"), Ticket.description.ilike(f"%{search}%")))
        return render_template(
            "tickets.html", tickets=q.order_by(Ticket.updated_at.desc()).all(), status=status, search=search
        )

    @app.get("/admin")
    @role_required("admin")
    def admin():
        return render_template(
            "admin.html",
            users=User.query.order_by(User.created_at.desc()).all(),
            categories=Category.query.order_by(Category.name).all(),
        )

    @app.post("/admin/categories")
    @role_required("admin")
    def category_add():
        name = request.form.get("name", "").strip()
        if name and len(name) <= 80 and not Category.query.filter_by(name=name).first():
            db.session.add(Category(name=name))
            db.session.commit()
            flash("Категория добавлена.", "success")
        else:
            flash("Проверьте название категории.", "error")
        return redirect(url_for("admin"))

    @app.post("/admin/users/<int:user_id>/role")
    @role_required("admin")
    def user_role(user_id):
        user = db.get_or_404(User, user_id)
        role = request.form.get("role")
        if role in dict(ROLES):
            if user.id == current_user.id and role != "admin":
                flash("Нельзя понизить роль собственной учётной записи.", "error")
            elif user.role == "admin" and role != "admin" and User.query.filter_by(role="admin").count() <= 1:
                flash("Нельзя удалить последнюю учётную запись администратора.", "error")
            else:
                user.role = role
                db.session.commit()
                flash("Роль обновлена.", "success")
        return redirect(url_for("admin"))

    @app.get("/notifications")
    @login_required
    def notifications():
        items = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
        for item in items:
            item.is_read = True
        db.session.commit()
        return render_template("notifications.html", items=items)

    @app.get("/health")
    def health():
        return {"status": "ok"}, 200

    @app.cli.command("init-db")
    def init_db():
        """Create tables for a fresh local development database."""
        db.create_all()
        seed_database()

    @app.cli.command("seed-db")
    def seed_db_command():
        """Create default categories and the first administrator."""
        seed_database()

    def seed_database():
        if Category.query.count() == 0:
            db.session.add_all(
                [
                    Category(name=n)
                    for n in ["Доступы", "Оборудование", "Программное обеспечение", "Сеть", "Общие вопросы"]
                ]
            )
        if not User.query.filter_by(email="admin@deskflow.local").first():
            bootstrap_password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD")
            if not bootstrap_password or len(bootstrap_password) < 12:
                raise RuntimeError(
                    "Set BOOTSTRAP_ADMIN_PASSWORD (at least 12 characters) before creating the first administrator."
                )
            admin_user = User(name="Администратор", email="admin@deskflow.local", role="admin")
            admin_user.set_password(bootstrap_password)
            db.session.add(admin_user)
        db.session.commit()
        print("Начальные данные проверены. Учётная запись: admin@deskflow.local.")

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("error.html", code=403, message="Недостаточно прав для выполнения действия."), 403

    @app.errorhandler(404)
    def not_found(_):
        return render_template("error.html", code=404, message="Запись не найдена или у вас нет к ней доступа."), 404

    return app


app = create_app()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))  # nosec B104
