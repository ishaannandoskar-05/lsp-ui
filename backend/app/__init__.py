"""Flask application factory for the LSP lending backend."""

import logging
import os

from flask import Flask

from app.extensions import cors, db, jwt
from app.middleware.auth_middleware import register_jwt_callbacks
from app.middleware.error_handler import register_error_handlers
from app.middleware.security_middleware import register_security_middleware
from app.middleware.validation_middleware import register_request_validation_hooks
from app.routes.application_routes import application_bp
from app.routes.auth_routes import auth_bp
from config import get_config


def _configure_logging(app: Flask) -> None:
    """Configure application logging without leaking sensitive fields."""
    log_level = logging.DEBUG if app.debug else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def _validate_runtime_secrets(app: Flask) -> None:
    """Ensure required secrets and database URI are configured before serving."""
    if app.config.get("TESTING"):
        return

    missing = []
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        missing.append("DATABASE_URL")
    if not app.config.get("JWT_SECRET_KEY"):
        missing.append("JWT_SECRET_KEY")
    if not app.config.get("SECRET_KEY"):
        missing.append("FLASK_SECRET_KEY")

    if missing:
        raise RuntimeError(
            "Missing required environment variables: "
            + ", ".join(missing)
            + ". Copy .env.example to .env and configure valid values."
        )


def create_app(config_name: str | None = None, config_overrides: dict | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    config_cls = get_config(config_name)
    app.config.from_object(config_cls)

    if config_overrides:
        app.config.update(config_overrides)

    _configure_logging(app)
    _validate_runtime_secrets(app)

    # Initialize core extensions
    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={
            r"/api/*": {
                "origins": app.config.get("CORS_ORIGINS", ["http://localhost:5173"]),
                "methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
                "allow_headers": ["Content-Type", "Authorization"],
                "supports_credentials": True,
            }
        },
    )

    # Register middleware and JWT callbacks
    register_jwt_callbacks(app)
    register_security_middleware(app)
    register_request_validation_hooks(app)
    register_error_handlers(app)

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(application_bp)

    # Create database tables automatically in development if requested
    if os.getenv("AUTO_CREATE_TABLES", "false").strip().lower() == "true":
        with app.app_context():
            db.create_all()

    return app
