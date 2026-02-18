"""
WSGI Entry Point for DELODUR CORPORATION Accounting System
Production deployment with Gunicorn
"""
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(__file__))

# Import the Flask application
from app_production import app
from config import get_config

# Configure the app for production
config_class = get_config(os.getenv('FLASK_ENV', 'production'))
app.config.from_object(config_class)

# Initialize security middleware
from security import SecurityMiddleware
security = SecurityMiddleware(app)

if __name__ == "__main__":
    # This is used when running with python wsgi.py
    # In production, use: gunicorn wsgi:app
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', 5001)))
else:
    # This is the WSGI application object
    application = app
