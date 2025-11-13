# app/views.py

from flask import redirect, url_for, request
from flask_admin import AdminIndexView
from flask_admin.contrib.sqla import ModelView

from flask_login import current_user

# Import your models here to use them in the views
from .models import Page, User 
from .extensions import db


# --- 1. Secure the Main Admin Index Page ---
class SecureAdminIndexView(AdminIndexView):
    def is_accessible(self):
        # Deny access if not authenticated or not admin
        if not current_user.is_authenticated:
            return False
        return current_user.is_admin

    def inaccessible_callback(self, name, **kwargs):
        # Redirect to the login page if not authorized
        return redirect(url_for('auth.login', next=request.url))

# --- 2. Base Secure Model View ---
class SecureModelView(ModelView):
    def is_accessible(self):
        if not current_user.is_authenticated:
            return False
        return current_user.is_admin

    def inaccessible_callback(self, name, **kwargs):
        return redirect(url_for('auth.login', next=request.url))

# --- 3. Custom View for Page Model ---
class PageView(SecureModelView):
    # The 'content' column is a TEXT field, which should use a textarea widget. 
    # Flask-Admin usually handles this, but we can configure the form columns explicitly.
    form_columns = ['slug', 'title', 'description'] 

# --- 4. Custom View for User Model (The Robust Fix) ---
class UserView(SecureModelView):
    form_columns = ['username', 'is_admin']
    
    # You may also want to list the columns shown on the index page:
    column_list = ['username', 'is_admin']

    # We will need to define a custom field for password handling when hashing is implemented.

class PodModeView(SecureModelView):
    form_columns = ['mode_name', 'arabic_mode_name', 'slug', 'description']