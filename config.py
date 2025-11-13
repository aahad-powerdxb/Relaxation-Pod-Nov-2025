# config.py
import os
basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL',
                                             'sqlite:///' + os.path.join(basedir, 'data.sqlite'))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Session configuration
    SESSION_COOKIE_SECURE = os.environ.get('FLASK_CONFIG') == 'production'
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24  # 24 hours
    # OSC configuration (can be set in .env)
    # Host and ports are separated: one port for where this app sends TO
    # (OSC_SEND_PORT), and one where this app LISTENS for incoming OSC
    # messages (OSC_LISTEN_PORT).
    # Two separate host configs: where this app SENDS TO, and where it
    # LISTENS. Sending to 0.0.0.0 is invalid — use a concrete address.
    OSC_SEND_HOST = os.environ.get('OSC_SEND_HOST', '127.0.0.1')
    OSC_LISTEN_HOST = os.environ.get('OSC_LISTEN_HOST', '0.0.0.0')
    # Port where the Flask app will send OSC messages to (target remote)
    OSC_SEND_PORT = int(os.environ.get('OSC_SEND_PORT', '8000'))
    # Port where the Flask app listens for incoming OSC messages
    OSC_LISTEN_PORT = int(os.environ.get('OSC_LISTEN_PORT', '8001'))
    # If set to a truthy value (1/true/yes) the app will start an OSC listener
    START_OSC_SERVER = os.environ.get('START_OSC_SERVER', 'False').lower() in ('1', 'true', 'yes')

class DevelopmentConfig(Config):
    DEBUG = True
    # In development, start the OSC server by default to simplify testing
    START_OSC_SERVER = True

class ProductionConfig(Config):
    DEBUG = False