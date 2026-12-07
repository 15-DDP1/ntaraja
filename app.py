import os
from dotenv import load_dotenv
from flask import Flask
from blueprints.auth import auth_bp
from blueprints.home import home_bp
from blueprints.materials import materials_bp
from blueprints.preferences import prefs_bp
from blueprints.quiz import quiz_bp

load_dotenv()


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ["FLASK_SECRET_KEY"]
    app.config["MAX_CONTENT_LENGTH"] = int(os.getenv("MAX_UPLOAD_MB", "16")) * 1024 * 1024
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.register_blueprint(auth_bp)
    app.register_blueprint(home_bp)
    app.register_blueprint(materials_bp)
    app.register_blueprint(quiz_bp)
    app.register_blueprint(prefs_bp)
    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
