from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

notifications_bp = Blueprint('notifications', __name__)

@notifications_bp.route('/', methods=['GET'])
@jwt_required()
def get_notifications():
    return jsonify({'unread': 0, 'notifications': []}), 200
