from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from database import db, Friendship, User

friends_bp = Blueprint('friends', __name__)

@friends_bp.route('/', methods=['GET'])
@jwt_required()
def get_friends():
    user_id = int(get_jwt_identity())
    friendships = Friendship.query.filter(
        ((Friendship.requester_id == user_id) | (Friendship.receiver_id == user_id)),
        Friendship.status == 'accepted'
    ).all()
    
    friends_list = []
    for f in friendships:
        friend_id = f.receiver_id if f.requester_id == user_id else f.requester_id
        friend = User.query.get(friend_id)
        if friend:
            friends_list.append(friend.to_dict())
    return jsonify(friends_list), 200

@friends_bp.route('/pending', methods=['GET'])
@jwt_required()
def get_pending_friends():
    user_id = int(get_jwt_identity())
    pending = Friendship.query.filter_by(receiver_id=user_id, status='pending').all()
    
    pending_list = []
    for p in pending:
        requester = User.query.get(p.requester_id)
        if requester:
            req_data = requester.to_dict()
            req_data['friendship_id'] = p.id
            pending_list.append(req_data)
    return jsonify(pending_list), 200

@friends_bp.route('/send/<int:receiver_id>', methods=['POST'])
@jwt_required()
def send_request(receiver_id):
    user_id = int(get_jwt_identity())
    if user_id == receiver_id:
        return jsonify({'error': 'Cannot add yourself'}), 400
        
    existing = Friendship.query.filter(
        ((Friendship.requester_id == user_id) & (Friendship.receiver_id == receiver_id)) |
        ((Friendship.requester_id == receiver_id) & (Friendship.receiver_id == user_id))
    ).first()
    if existing:
        return jsonify({'error': 'Request already exists or already friends'}), 400
        
    new_friendship = Friendship(requester_id=user_id, receiver_id=receiver_id, status='pending')
    db.session.add(new_friendship)
    db.session.commit()
    return jsonify({'message': 'Friend request sent'}), 201

@friends_bp.route('/accept/<int:receiver_id>', methods=['PUT', 'POST'])
@jwt_required()
def accept_request(receiver_id):
    user_id = int(get_jwt_identity())
    # receiver_id here is actually the ID of the user who sent the request, so in DB requester_id = receiver_id
    f = Friendship.query.filter_by(requester_id=receiver_id, receiver_id=user_id, status='pending').first()
    if not f:
        return jsonify({'error': 'No pending request'}), 404
        
    f.status = 'accepted'
    db.session.commit()
    return jsonify({'message': 'Accepted'}), 200

@friends_bp.route('/reject/<int:receiver_id>', methods=['DELETE', 'POST'])
@jwt_required()
def reject_request(receiver_id):
    user_id = int(get_jwt_identity())
    f = Friendship.query.filter_by(requester_id=receiver_id, receiver_id=user_id, status='pending').first()
    if f:
        db.session.delete(f)
        db.session.commit()
    return jsonify({'message': 'Rejected'}), 200
