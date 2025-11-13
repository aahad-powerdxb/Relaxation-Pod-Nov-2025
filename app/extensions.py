from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate

# create extension objects here to avoid circular imports
db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()