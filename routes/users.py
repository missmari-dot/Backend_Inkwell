from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from database import db, User

users_bp = Blueprint('users', __name__)

@users_bp.route('/search', methods=['GET'])
@jwt_required()
def search_users():
    current_user_id = int(get_jwt_identity())
    query = request.args.get('q', '')
    if not query:
        return jsonify([]), 200
        
    users = User.query.filter(User.username.ilike(f"%{query}%")).all()
    # Exclude current user from results
    users_list = [u.to_dict() for u in users if u.id != current_user_id]
    return jsonify(users_list), 200
