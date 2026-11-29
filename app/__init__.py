"""
app/ — the Daraz Clone Flask package.

create_app() builds the application. Each feature lives in its own module
(a Flask Blueprint):

    auth.py       accounts, login, profile, admin_required      (blueprint "auth")
    products.py   homepage, product listing and detail          (blueprint "main")
    cart.py       cart and wishlist                             (blueprint "cart")
    orders.py     checkout, orders, reviews, validate_order()   (blueprint "orders")
    coupons.py    coupon helpers (no routes)
    dashboard.py  customer dashboard                            (blueprint "dashboard")
    admin.py      admin dashboard pages                         (blueprint "admin")
    api.py        JSON REST API for Postman / JMeter            (blueprint "api")
    images.py     product image uploads (no routes)
    pages.py      footer info pages: About, Help, Policies, Contact (blueprint "pages")
    db.py         MySQL connection helpers

templates/ and static/ sit inside this package; Flask finds them automatically.
Endpoint names include the blueprint, e.g. url_for("main.products").

Run with:  python run.py   then open http://localhost:5000/
"""

from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, current_user
from flask_wtf.csrf import CSRFProtect
from mysql.connector import Error as MySQLError

from .config import Config

# ---------------------------------------------------------------------
# Extensions are created once here and attached to the app in create_app().
# Other modules import them from the package, e.g. `from . import bcrypt`.
# ---------------------------------------------------------------------
bcrypt = Bcrypt()                # hashes passwords (never stored as plain text)
csrf = CSRFProtect()             # CSRF token check on every POST form
login_manager = LoginManager()   # remembers who is logged in (user id in the session)


def create_app():
    """Build and return the Flask application."""
    app = Flask(__name__)
    # SECRET_KEY and DB_* values from .env, plus the session-cookie security
    # settings (HttpOnly, SameSite, 24 h lifetime, CSRF token limit) — see config.py.
    app.config.from_object(Config)

    # Largest request Flask will accept (protects against huge image uploads).
    # Anything bigger is rejected with "413 Request Entity Too Large".
    app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2 MB

    # --- Extensions ---
    bcrypt.init_app(app)
    csrf.init_app(app)  # forms must include {{ form.hidden_tag() }} or {{ csrf_token() }}
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"  # where @login_required sends anonymous users
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "error"
    # The User class, user_loader and unauthorized handler live in auth.py.

    # --- Blueprints (one per feature area) ---
    from .admin import admin_bp
    from .api import api_bp, api_json, register_csrf_exemptions
    from .auth import auth_bp, get_safe_referrer
    from .cart import cart_bp, get_cart_count
    from .dashboard import dashboard_bp
    from .orders import orders_bp
    from .pages import pages_bp
    from .products import get_all_categories, main_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(pages_bp)
    register_csrf_exemptions(csrf)  # API write routes work from Postman with just the session cookie

    # --- Context processor: values every template needs ---
    @app.context_processor
    def inject_global_template_data():
        """Values every page needs (used by base.html):

        all_categories -> the category strip under the navbar
        cart_count     -> the number on the navbar cart badge (0 when logged out)
        """
        try:
            cart_count = 0
            if current_user.is_authenticated:
                cart_count = get_cart_count(current_user.id)
            return {"all_categories": get_all_categories(), "cart_count": cart_count}
        except MySQLError:
            # Database down: still render the page (e.g. the 500 page) with an
            # empty category strip instead of failing a second time.
            app.logger.exception("Could not load navbar data")
            return {"all_categories": [], "cart_count": 0}

    # --- Error handlers ---
    # API paths (/api/...) always get JSON; browser pages get a friendly HTML page
    # that keeps the navbar, flash area and footer.
    @app.errorhandler(404)
    def handle_404(error):
        """Unknown URL, or abort(404) for a missing product/order."""
        if request.path.startswith("/api/"):
            return jsonify({"error": "Endpoint or resource not found."}), 404
        return render_template("404.html"), 404

    @app.errorhandler(403)
    def handle_403(error):
        """abort(403). (Customers opening /admin pages are redirected by
        admin_required with a "403" flash message instead.)"""
        if request.path.startswith("/api/"):
            return jsonify({"error": "Access forbidden."}), 403
        return render_template("403.html"), 403

    @app.errorhandler(500)
    def handle_500(error):
        """Any unhandled error (including database errors) when debug mode is off.
        With debug=True (python run.py) Flask shows its debugger instead."""
        if request.path.startswith("/api/"):
            return jsonify({"error": "Internal server error."}), 500
        return render_template("500.html"), 500

    @app.errorhandler(413)
    def handle_file_too_large(error):
        """Uploads over MAX_CONTENT_LENGTH (2 MB) end up here."""
        if request.path.startswith("/api/"):
            return api_json({"error": "Request body too large (max 2 MB)."}, 413)
        flash("That file is too large. Images must be 2 MB or smaller.", "error")
        # A real redirect (302) back to the form page; a redirect sent with
        # status 413 would not be followed by the browser.
        return redirect(get_safe_referrer() or url_for("main.index"))

    return app
