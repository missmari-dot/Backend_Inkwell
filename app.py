from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from database import db
from routes.auth import auth_bp
from routes.articles import articles_bp
from routes.friends import friends_bp
from routes.users import users_bp
from routes.profile import profile_bp
from routes.notifications import notifications_bp

def create_app():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:passer123@localhost:5432/blogdb'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_SECRET_KEY'] = 'inkwell-super-secret-key-2026'

    CORS(app)
    db.init_app(app)
    jwt = JWTManager(app)

    with app.app_context():
        db.create_all()

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(articles_bp, url_prefix='/api/articles')
    app.register_blueprint(friends_bp, url_prefix='/api/friends')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(profile_bp, url_prefix='/api/profile')
    app.register_blueprint(notifications_bp, url_prefix='/api/notifications')

    @app.route('/')
    def index():
        return jsonify({"message": "Welcome to Inkwell API"})

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
