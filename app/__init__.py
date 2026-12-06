import os
from flask import Flask, session, g
from werkzeug.middleware.proxy_fix import ProxyFix
from config import Config
from app.models import db, User

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    # Initialize extensions
    db.init_app(app)

    # Ensure upload folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # User loader hook for session-based auth
    @app.before_request
    def load_logged_in_user():
        user_id = session.get('user_id')
        if user_id is None:
            g.user = None
        else:
            g.user = db.session.get(User, user_id)

    # Global template context processor
    @app.context_processor
    def inject_globals():
        return {
            'current_user': g.user,
            'app_name': 'FoodBridge'
        }

    # Template filter for dates
    @app.template_filter('datetimeformat')
    def datetimeformat(value, format='%b %d, %Y %I:%M %p'):
        if value is None:
            return ""
        return value.strftime(format)

    @app.template_filter('timeago')
    def timeago(dt):
        if not dt:
            return ""
        from datetime import datetime, timezone
        now = datetime.now()
        dt_naive = dt.replace(tzinfo=None) if hasattr(dt, 'tzinfo') and dt.tzinfo else dt
        diff = now - dt_naive
        seconds = diff.total_seconds()
        if seconds < 60:
            return "just now"
        elif seconds < 3600:
            m = int(seconds // 60)
            return f"{m}m ago"
        elif seconds < 86400:
            h = int(seconds // 3600)
            return f"{h}h ago"
        else:
            d = int(seconds // 86400)
            return f"{d}d ago"

    # Register blueprints
    from app.main.routes import bp as main_bp
    app.register_blueprint(main_bp)

    from app.auth.routes import bp as auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')

    from app.restaurant.routes import bp as restaurant_bp
    app.register_blueprint(restaurant_bp, url_prefix='/restaurant')

    from app.ngo.routes import bp as ngo_bp
    app.register_blueprint(ngo_bp, url_prefix='/ngo')

    from app.admin.routes import bp as admin_bp
    app.register_blueprint(admin_bp, url_prefix='/admin')

    return app
