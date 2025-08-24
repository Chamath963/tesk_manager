import os
import sys
# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from src.models.user import db
from src.models.rule import Rule
from src.models.track import Track
from src.models.task import Task
from src.models.daily_light_task import DailyLightTask, DailyLightTaskProgress
from src.models.advice import Advice
from src.models.future_item import FutureItem
from src.models.session import Session
from src.routes.user import user_bp
from src.routes.rules import rules_bp
from src.routes.tracks import tracks_bp
from src.routes.tasks import tasks_bp
from src.routes.daily_light_tasks import daily_light_tasks_bp
from src.routes.advices import advices_bp
from src.routes.future_items import future_items_bp
from src.routes.sessions import sessions_bp
from src.routes.ai import ai_bp

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
app.config['SECRET_KEY'] = 'asdf#FGSgvasgf$5$WGT'
app.config['JWT_SECRET_KEY'] = 'jwt-secret-string'

# Enable CORS for all routes
CORS(app)

# Initialize JWT
jwt = JWTManager(app)

# Register blueprints
app.register_blueprint(user_bp, url_prefix='/api')
app.register_blueprint(rules_bp, url_prefix='/api')
app.register_blueprint(tracks_bp, url_prefix='/api')
app.register_blueprint(tasks_bp, url_prefix='/api')
app.register_blueprint(daily_light_tasks_bp, url_prefix='/api')
app.register_blueprint(advices_bp, url_prefix='/api')
app.register_blueprint(future_items_bp, url_prefix='/api')
app.register_blueprint(sessions_bp, url_prefix='/api')
app.register_blueprint(ai_bp, url_prefix='/api')

# uncomment if you need to use database
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "postgresql://user:password@host:port/database_name") # Replace with your serv00.com PostgreSQL credentials
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)
with app.app_context():
    db.create_all()

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    static_folder_path = app.static_folder
    if static_folder_path is None:
            return "Static folder not configured", 404

    if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
        return send_from_directory(static_folder_path, path)
    else:
        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        else:
            return "index.html not found", 404

