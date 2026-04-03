from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
from database import db, User

profile_bp = Blueprint('profile', __name__)

@profile_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_stats():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
        
    return jsonify({
        'total_articles': user.articles.count() if hasattr(user.articles, 'count') else len(user.articles),
        'total_likes': sum(a.likes.count() for a in user.articles),
        'total_comments': sum(a.comments.count() for a in user.articles),
        'friends_count': 0, # Could be calculated from Friendship table
        'member_since': user.created_at.isoformat() if user.created_at else None
    }), 200

@profile_bp.route('/', methods=['PUT', 'POST'])
@jwt_required()
def update_profile():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    data = request.get_json()
    
    if 'full_name' in data:
        user.name = data['full_name']
    if 'bio' in data:
        user.bio = data['bio']
    if 'avatar_color' in data:
        user.avatar_color = data['avatar_color']
        
    db.session.commit()
    return jsonify({'message': 'Profile updated', 'user': user.to_dict()}), 200

@profile_bp.route('/password', methods=['PUT', 'POST'])
@jwt_required()
def update_password():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    data = request.get_json()
    
    current_password = data.get('current_password')
    new_password = data.get('new_password')
    
    if not current_password or not new_password:
        return jsonify({'error': 'Missing fields'}), 400
        
    if not check_password_hash(user.password_hash, current_password):
        return jsonify({'error': 'Mot de passe actuel incorrect'}), 401
        
    user.password_hash = generate_password_hash(new_password)
    db.session.commit()
    return jsonify({'message': 'Password updated'}), 200
