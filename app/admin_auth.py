# app/admin_auth.py
from .extensions import login_manager
from .models import User

# This function is required by Flask-Login to reload the user object from the user ID stored in the session.
@login_manager.user_loader
def load_user(user_id):
    # This is where Flask-Login gets the user from the database
    return User.query.get(int(user_id))