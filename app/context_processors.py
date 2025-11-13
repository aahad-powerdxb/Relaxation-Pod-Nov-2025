from flask import session

def inject_language():
    """Make current language available to all templates."""
    return {'current_language': session.get('language', 'english')}