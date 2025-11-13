from dotenv import load_dotenv
load_dotenv()

from app import create_app
from app.extensions import db
import os

config_name = os.environ.get('FLASK_CONFIG', 'development')
app = create_app(config_name)

# --- New Database Initialization Logic ---
# This block runs AFTER the app is created and BEFORE the server starts.
# It ensures the database tables exist in the development environment.
with app.app_context():
    db.create_all()
    print("Database check complete. Tables ensured.")
# ----------------------------------------

if __name__ == '__main__':
    # Development server only
    # Use 0.0.0.0 to make the server accessible from other devices
    app.run(host='0.0.0.0', port=5000, debug=(config_name=='development'))