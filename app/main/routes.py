from flask import redirect, render_template, request, url_for, session
from . import main
from ..models import Page, PodMode

from flask import current_app

@main.route('/')
def start_page():
    # Disable template caching in development
    if current_app.config['DEBUG']:
        current_app.config['TEMPLATES_AUTO_RELOAD'] = True
        
    slug = 'start'
    # Reset language session when loading the start page
    # This ensures the only way to reset language is to visit the start page
    try:
        session.pop('language', None)  # Remove language from session if it exists
        current_app.logger.info('Reset session language on start page')
    except Exception:
        current_app.logger.exception('Failed to reset session language')

    # Example: Query the page by its unique slug
    page_data = Page.query.filter_by(slug=slug).first()
    
    # 1. Check if the SQLAlchemy object was found
    if page_data:
        # If found, access attributes using DOT notation
        page_title = page_data.title
        page_description = page_data.description
        
    else:
        # 2. Handle case where page is not found (page_data is None)
        # Use a fallback dictionary and access its keys using BRACKET notation
        page_title = 'Page Not Found'
        page_description = 'The requested content page (slug: '+slug+') could not be found in the database.'
        
    # 3. Render the template using the extracted variables
    return render_template('main/start.html',
                           title=page_title,       # Variables are consistently strings now
                           description=page_description) # Variables are consistently strings now

@main.route('/selection')
def selection_page():
    # Fetch all PodMode records from the database and order them
    # You can change the ordering column as needed (e.g. by name or id)
    mode_datas = PodMode.query.order_by(PodMode.id).all()

    # If there are no modes in the database, redirect back to start
    if not mode_datas:
        return redirect(url_for('main.start_page'))
    
    for modes in mode_datas:
        print("modes:", modes)

    # mode_datas is a list of PodMode objects — pass directly to template
    return render_template('main/selection.html', modes=mode_datas)
    
@main.route('/session')
def session_page():
    slug = request.args.get('slug', "ground")
    
    # 2. Fetch the corresponding PodMode object from the database
    mode_data = PodMode.query.filter_by(slug=slug).first()

    # 3. Handle if mode is not found
    if not mode_data:
        # Fallback to start page or render an error if necessary
        mode_data = {'mode_name': 'Error', 'arabic_mode_name': 'خطأ', 'slug': slug}
    
    # Pass the entire object/dictionary to the template
    return render_template('main/session.html', mode=mode_data)

@main.route('/sse-test')
def sse_test():
    """A test page for SSE functionality"""
    return render_template('main/sse_test.html')