import os
import sys

# Add the project directory to the Python path
sys.path.insert(0, os.path.dirname(__file__))

# Set the environment to production
os.environ["FLASK_ENV"] = "production"

# Import the Flask app instance
from src.main import app as application


