"""
Flask application factory for the Accounts & Payments Service API.
"""
import flask as fl
import api.models as models
import api.routes as routes


def create_app(log_level, config_class=None):
    app = fl.Flask(__name__)
    app.logger.setLevel(log_level)
    app.config.from_object(config_class)
    app.config["SQLALCHEMY_DATABASE_URI"] = config_class.database_url
    models.db.init_app(app)
    models.migrate.init_app(app, models.db, render_as_batch=True)
    routes.register_blueprints(app)
    return app
