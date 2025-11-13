# app/auth/__init__.py
from flask import Blueprint

# Create the new Blueprint object for authentication routes
auth = Blueprint('auth', __name__)

from . import routes