# app/__init__.py (Updated)

from flask import Flask, redirect, url_for, request, session
from .extensions import db, login_manager, migrate

from flask_admin import Admin
from .models import Page, User, PodMode # Import models for table registration
from .views import SecureAdminIndexView, PageView, UserView, PodModeView # <--- NEW IMPORT

from flask_login import current_user

from concurrent.futures import ThreadPoolExecutor
import atexit
import signal

# --- NEW IMPORT ---
from .discovery import start_discovery_thread # Import the new registration function

def create_app(config_name=None):
    from config import DevelopmentConfig, ProductionConfig
    app = Flask(__name__, instance_relative_config=False)
    
    def signal_handler(sig, frame):
        """Handle shutdown signals gracefully"""
        print("\nShutting down...")
        # Import here to avoid circular imports
        from .api.routes import shutdown_osc_server
        shutdown_osc_server()
        # Let the default handler take care of actually stopping Flask
        original_handler = signal.getsignal(sig)
        signal.signal(sig, original_handler)
        raise KeyboardInterrupt
    
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Force template reloading
    app.config['TEMPLATES_AUTO_RELOAD'] = True
    
    if config_name is None:
        config_name = __import__('os').environ.get('FLASK_CONFIG', 'development')

    if config_name == 'production':
        app.config.from_object(ProductionConfig)
    else:
        app.config.from_object(DevelopmentConfig)

    # initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login' 

    migrate.init_app(app, db)

    # initialize a simple ThreadPoolExecutor for background tasks
    # attach it to the app so views can use `current_app.executor`.
    app.executor = ThreadPoolExecutor(max_workers=4)

    # Ensure the executor is shutdown when the process exits
    atexit.register(lambda: app.executor.shutdown(wait=False))

    # Import the auth file to register the user loader
    from . import admin_auth

    # Initialize Flask-Admin
    admin = Admin(app,
                  name='Admin Panel',
                  template_mode='bootstrap3',
                  index_view=SecureAdminIndexView()) # Use Secure Index View

    # Add model views to Flask-Admin (using the custom views)
    admin.add_view(PageView(Page, db.session))
    admin.add_view(UserView(User, db.session)) # Use the UserView with the form fix
    admin.add_view(PodModeView(PodMode, db.session)) # Use the UserView with the form fix

    # register context processors
    from .context_processors import inject_language
    app.context_processor(inject_language)

    # register blueprints
    from .main import main as main_bp
    app.register_blueprint(main_bp)

    from .api import api as api_bp
    app.register_blueprint(api_bp, url_prefix='/api')

    from .auth import auth as auth_bp
    app.register_blueprint(auth_bp)
    
    # Optionally start the OSC server in a background thread if configured
    if app.config.get('START_OSC_SERVER'):
        # When running with the Flask reloader (debug mode) the process is
        # started twice (a watcher parent and the actual server child). We
        # only want to start background threads (like the OSC server) in the
        # real serving process. Detect that using WERKZEUG_RUN_MAIN or when
        # not in debug mode.
        import os
        if os.environ.get('WERKZEUG_RUN_MAIN') == 'true' or not app.debug:
            try:
                from .api.routes import start_osc_server
                # listen host/port (bind address for incoming OSC)
                host = app.config.get('OSC_LISTEN_HOST', '0.0.0.0')
                port = app.config.get('OSC_LISTEN_PORT', 8001)
                # pass the app object so start_osc_server can use app_context
                app.executor.submit(start_osc_server, host, port, app)
                app.logger.info('OSC server submitted to executor (%s:%s)', host, port)
            except Exception:
                app.logger.exception('Failed to start OSC server')
        else:
            app.logger.info('Skipping OSC server startup in reloader parent process')

    # --- START ZEROCONF DISCOVERY SERVICE ---
    # Only start in the main process (not the reloader parent or workers)
    import os
    if os.environ.get('WERKZEUG_RUN_MAIN') == 'true' or not app.debug:
        try:
            from .discovery import aggressive_network_cleanup
            app.executor.submit(aggressive_network_cleanup, app.logger)
            app.logger.info('Aggressive network cleanup submitted.')
        except Exception:
            app.logger.exception('Failed to submit network cleanup.')
            
        # Then, start the Zeroconf discovery thread
        app.executor.submit(start_discovery_thread, app)
    else:
        app.logger.info('Skipping Zeroconf startup in reloader parent process')
    
    return app