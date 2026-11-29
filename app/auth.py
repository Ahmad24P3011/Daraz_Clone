"""
auth.py — Accounts and login (Stage 2).

Password hashing, user look-ups, the Flask-Login User class, the
admin_required decorator, safe-redirect helpers, and the "auth" blueprint:
    /register, /login, /logout, /profile, /profile/edit, /profile/change-password

bcrypt and login_manager are created in app/__init__.py and shared here.
"""

from functools import wraps
from urllib.parse import urlparse

from flask import (Blueprint, flash, redirect, render_template, request,
                   session, url_for)
from flask_login import current_user, login_required, login_user, logout_user

from . import bcrypt, login_manager
from .db import close_db_connection, get_db_connection
from .forms import ChangePasswordForm, LoginForm, ProfileEditForm, RegistrationForm

auth_bp = Blueprint("auth", __name__)

# bcrypt (imported above) hashes passwords — we never store plain-text passwords.


# ---------- Password + user helpers ----------

def hash_password(plain_password):
    """Return a bcrypt hash of the given plain-text password."""
    return bcrypt.generate_password_hash(plain_password).decode("utf-8")


def check_password(plain_password, hashed_password):
    """Return True if the plain password matches the stored bcrypt hash."""
    if not plain_password or not hashed_password:
        return False
    return bcrypt.check_password_hash(hashed_password, plain_password)


def get_user_by_email(email):
    """Return the user row (as a dict) with this email, or None."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        return cursor.fetchone()
    finally:
        close_db_connection(conn)


def get_user_by_id(user_id):
    """Return the user row (as a dict) with this id, or None."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
        return cursor.fetchone()
    finally:
        close_db_connection(conn)


def create_user(username, email, password, role="customer"):
    """Hash the password, insert a new user and return the new user's id."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, email, password, role) VALUES (%s, %s, %s, %s)",
            (username, email.lower(), hash_password(password), role),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        close_db_connection(conn)


def update_user_profile(user_id, username, email):
    """Update a user's username and email. Return True if the user exists."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET username = %s, email = %s WHERE id = %s",
            (username, email.lower(), user_id),
        )
        conn.commit()
        # rowcount is 0 if no user has this id (or if nothing changed),
        # so we double-check that the user exists.
        return cursor.rowcount > 0 or get_user_by_id(user_id) is not None
    finally:
        close_db_connection(conn)


def change_user_password(user_id, new_password):
    """Hash and save a new password for the user. Return True on success."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET password = %s WHERE id = %s",
            (hash_password(new_password), user_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        close_db_connection(conn)


def email_already_registered(email, exclude_user_id=None):
    """Return True if another user already uses this email.

    exclude_user_id lets a user keep their own email when editing their profile.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        if exclude_user_id is None:
            cursor.execute("SELECT id FROM users WHERE email = %s", (email.lower(),))
        else:
            cursor.execute(
                "SELECT id FROM users WHERE email = %s AND id <> %s",
                (email.lower(), exclude_user_id),
            )
        return cursor.fetchone() is not None
    finally:
        close_db_connection(conn)


def username_already_taken(username, exclude_user_id=None):
    """Return True if another user already uses this username.

    exclude_user_id lets a user keep their own username when editing their profile.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        if exclude_user_id is None:
            cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        else:
            cursor.execute(
                "SELECT id FROM users WHERE username = %s AND id <> %s",
                (username, exclude_user_id),
            )
        return cursor.fetchone() is not None
    finally:
        close_db_connection(conn)


def is_safe_redirect_url(target):
    """Return True if target is a relative path on this site (e.g. '/profile').

    Stops "open redirect" attacks like /login?next=https://evil.example.
    """
    if not target:
        return False
    parts = urlparse(target)
    return (not parts.scheme and not parts.netloc
            and target.startswith("/") and not target.startswith("//"))


def get_safe_referrer():
    """Return the page the user came from as a local path (e.g. '/products/5').

    Returns None if there is no referrer or it points to another website.
    """
    referrer = request.referrer
    if not referrer:
        return None
    parts = urlparse(referrer)
    if parts.netloc and parts.netloc != request.host:
        return None  # came from another site — don't send them back there
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    return path if is_safe_redirect_url(path) else None


class User:
    """The logged-in user, built from a row of the users table.

    Flask-Login needs these four members: is_authenticated, is_active,
    is_anonymous and get_id(). We never keep the password hash on this object.
    """

    def __init__(self, row):
        self.id = row["id"]
        self.username = row["username"]
        self.email = row["email"]
        self.role = row["role"]
        self.created_at = row["created_at"]

    @property
    def is_authenticated(self):
        return True   # any User object represents a real, logged-in account

    @property
    def is_active(self):
        return True   # we have no "disabled account" feature yet

    @property
    def is_anonymous(self):
        return False  # anonymous visitors use Flask-Login's own class

    def get_id(self):
        return str(self.id)  # Flask-Login stores this string in the session

    @property
    def is_admin(self):
        return self.role == "admin"


@login_manager.user_loader
def load_user(user_id):
    """Called on every request to turn the id in the session back into a User."""
    row = get_user_by_id(int(user_id))
    return User(row) if row else None


@login_manager.unauthorized_handler
def handle_unauthorized():
    """Send logged-out users to /login, remembering where to bring them back.

    For a normal page (GET) we come back to that page. For a form button
    (POST, e.g. Add to Cart) the form URL can't be opened with GET after
    login, so we come back to the page the button was on instead.
    """
    flash(login_manager.login_message, login_manager.login_message_category)
    if request.method == "GET":
        next_url = request.full_path.rstrip("?")
    else:
        next_url = get_safe_referrer() or url_for("main.index")
    return redirect(url_for("auth.login", next=next_url))


def admin_required(f):
    """Allow the wrapped route only for logged-in admins.

    Anyone else gets a "403 forbidden"-style flash message and is sent home.
    """
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "admin":
            flash("403 — You do not have permission to access that page.", "error")
            return redirect(url_for("main.index"))
        return f(*args, **kwargs)
    return wrapper


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Show the registration form and create a customer account."""
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = RegistrationForm()
    if form.validate_on_submit():
        if email_already_registered(form.email.data):
            flash("That email is already registered.", "error")
        elif username_already_taken(form.username.data):
            flash("That username is already taken.", "error")
        else:
            create_user(form.username.data, form.email.data, form.password.data)
            flash("Account created. Please log in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Show the login form and log the user in."""
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = LoginForm()
    if form.validate_on_submit():
        row = get_user_by_email(form.email.data.lower())
        if row and check_password(form.password.data, row["password"]):
            login_user(User(row))
            # Make the session expire after PERMANENT_SESSION_LIFETIME (24 h, config.py)
            # instead of living until the browser is closed.
            session.permanent = True
            flash(f"Welcome back, {row['username']}!", "success")
            next_url = request.args.get("next")
            if is_safe_redirect_url(next_url):
                return redirect(next_url)
            return redirect(url_for("main.index"))
        # Same message for "no such email" and "wrong password" so attackers
        # can't find out which emails are registered.
        flash("Invalid email or password.", "error")
    return render_template("login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    """Log the current user out."""
    logout_user()
    session.pop("coupon_code", None)  # don't carry a coupon over to the next login
    flash("You have been logged out.", "success")
    return redirect(url_for("main.index"))


@auth_bp.route("/profile")
@login_required
def profile():
    """Show the logged-in user's details."""
    return render_template("profile.html", user=current_user)


@auth_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def profile_edit():
    """Let the user change their username and email."""
    form = ProfileEditForm()

    if request.method == "GET":
        # Pre-fill the form with the current values.
        form.username.data = current_user.username
        form.email.data = current_user.email

    if form.validate_on_submit():
        if email_already_registered(form.email.data, exclude_user_id=current_user.id):
            flash("That email is already registered.", "error")
        elif username_already_taken(form.username.data, exclude_user_id=current_user.id):
            flash("That username is already taken.", "error")
        else:
            update_user_profile(current_user.id, form.username.data, form.email.data)
            flash("Profile updated.", "success")
            return redirect(url_for("auth.profile"))
    return render_template("profile_edit.html", form=form)


@auth_bp.route("/profile/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    """Let the user change their password after confirming the current one."""
    form = ChangePasswordForm()
    if form.validate_on_submit():
        row = get_user_by_id(current_user.id)
        if not check_password(form.current_password.data, row["password"]):
            flash("Current password is incorrect.", "error")
        else:
            change_user_password(current_user.id, form.new_password.data)
            flash("Password changed successfully.", "success")
            return redirect(url_for("auth.profile"))
    return render_template("change_password.html", form=form)
