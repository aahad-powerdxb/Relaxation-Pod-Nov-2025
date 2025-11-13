# app/auth/routes.py
from flask import render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, current_user
from . import auth # The auth Blueprint object
from ..models import User # Import the User model

# NOTE: You'll need to create a simple form (e.g., using Flask-WTF) and 
# a login template (e.g., app/templates/login.html) for this to fully work.

@auth.route('/login', methods=['GET', 'POST'])
def login():
    # ... (existing code to check current_user.is_authenticated) ...
    if current_user.is_authenticated:
        return redirect(url_for('main.start_page'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        next_page = request.args.get('next') or url_for('main.start_page')

        user = User.query.filter_by(username=username).first()

        # FIX: Change 'admin' to the actual hardcoded password used for creation
        if user and user.verify_password(password): 
            
            # **Always log the user in first if credentials are correct**
            login_user(user, remember=True)
            
            if user.is_admin:
                flash('Admin Login successful!', 'success')
                return redirect(next_page)
            else:
                # Logged in, but not an admin. Send to homepage.
                flash(f'Welcome back, {user.username}! You are not authorized to view the admin panel.', 'warning')
                return redirect(url_for('main.start_page'))
        
        # This flash message is correct now, as it covers username not found OR incorrect password
        flash('Invalid username or password.', 'danger')
        
    return render_template('auth/login.html', title='Sign In')

@auth.route('/logout')
def logout():
    logout_user()
    flash('You have been logged out.', 'success')
    return redirect(url_for('main.start_page'))