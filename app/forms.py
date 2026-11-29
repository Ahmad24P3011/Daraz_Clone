"""
forms.py — All Flask-WTF forms used by the app.

Flask-WTF adds a hidden CSRF token to every form automatically; templates
just need to render {{ form.hidden_tag() }} inside the <form>.

Note on email validation: WTForms' built-in Email() validator needs an extra
package (email_validator) and rejects ".local" addresses such as
admin@daraz.local, so we use a simple, readable regular expression instead.
"""

from flask_wtf import FlaskForm
from wtforms import EmailField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, EqualTo, Length, Regexp

# ---------- Reusable rules ----------

# something@something.something, with no spaces
EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

# letters, digits and underscore only
USERNAME_PATTERN = r"^[A-Za-z0-9_]+$"

# Same rule for the browser's built-in check (pattern="..." on the input).
# Client-side checks are only a convenience; the validators above still run
# on the server for every submit.
USERNAME_HTML_ATTRS = {
    "pattern": "[A-Za-z0-9_]{3,30}",
    "title": "3 to 30 characters: letters, digits and underscores only",
}


def strip_whitespace(value):
    """Remove spaces the user may have typed before/after a value."""
    return value.strip() if isinstance(value, str) else value


def username_validators():
    """Rules shared by registration and profile edit."""
    return [
        DataRequired(message="Username is required."),
        Length(min=3, max=30, message="Username must be 3 to 30 characters."),
        Regexp(USERNAME_PATTERN,
               message="Username may only contain letters, digits and underscores."),
    ]


def email_validators():
    """Rules shared by every form that asks for an email."""
    return [
        DataRequired(message="Email is required."),
        Length(max=120, message="Email must be at most 120 characters."),
        Regexp(EMAIL_PATTERN, message="Enter a valid email address."),
    ]


# ---------- Forms ----------

class RegistrationForm(FlaskForm):
    username = StringField("Username", validators=username_validators(),
                           filters=[strip_whitespace], render_kw=USERNAME_HTML_ATTRS)
    email = EmailField("Email", validators=email_validators(),
                        filters=[strip_whitespace])
    password = PasswordField("Password", validators=[
        DataRequired(message="Password is required."),
        Length(min=8, message="Password must be at least 8 characters."),
    ])
    confirm_password = PasswordField("Confirm Password", validators=[
        DataRequired(message="Please confirm your password."),
        EqualTo("password", message="Passwords do not match."),
    ], render_kw={"minlength": 8})
    submit = SubmitField("Create Account")


class LoginForm(FlaskForm):
    email = EmailField("Email", validators=email_validators(),
                        filters=[strip_whitespace])
    password = PasswordField("Password", validators=[
        DataRequired(message="Password is required."),
    ])
    submit = SubmitField("Login")


class ProfileEditForm(FlaskForm):
    username = StringField("Username", validators=username_validators(),
                           filters=[strip_whitespace], render_kw=USERNAME_HTML_ATTRS)
    email = EmailField("Email", validators=email_validators(),
                        filters=[strip_whitespace])
    submit = SubmitField("Update Profile")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField("Current Password", validators=[
        DataRequired(message="Current password is required."),
    ])
    new_password = PasswordField("New Password", validators=[
        DataRequired(message="New password is required."),
        Length(min=8, message="New password must be at least 8 characters."),
    ])
    confirm_new_password = PasswordField("Confirm New Password", validators=[
        DataRequired(message="Please confirm your new password."),
        EqualTo("new_password", message="Passwords do not match."),
    ], render_kw={"minlength": 8})
    submit = SubmitField("Change Password")
