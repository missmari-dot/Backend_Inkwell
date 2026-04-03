from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from database import db, Article, ArticleLike, Comment, Friendship

articles_bp = Blueprint('articles', __name__)

@articles_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def dashboard():
    user_id = int(get_jwt_identity())
    
    my_articles = Article.query.filter_by(author_id=user_id).order_by(Article.created_at.desc()).all()
    
    friendships = Friendship.query.filter(
        ((Friendship.requester_id == user_id) | (Friendship.receiver_id == user_id)),
        Friendship.status == 'accepted'
    ).all()
    friend_ids = [f.receiver_id if f.requester_id == user_id else f.requester_id for f in friendships]
    
    feed_articles = Article.query.filter(
        (Article.author_id != user_id) &
        (Article.is_public == True) &
        (Article.author_id.in_(friend_ids))
    ).order_by(Article.created_at.desc()).limit(30).all()
    
    return jsonify({
        'my_articles': [a.to_dict(current_user_id=user_id) for a in my_articles],
        'friend_articles': [a.to_dict(current_user_id=user_id) for a in feed_articles]
    }), 200

@articles_bp.route('/', methods=['GET'])
@jwt_required()
def get_articles():
    user_id = int(get_jwt_identity())
    articles = Article.query.filter_by(author_id=user_id).order_by(Article.created_at.desc()).all()
    return jsonify([a.to_dict(current_user_id=user_id) for a in articles]), 200

@articles_bp.route('/', methods=['POST'])
@jwt_required()
def create_article():
    user_id = int(get_jwt_identity())
    data = request.get_json()
    new_article = Article(
        title=data.get('title'),
        content=data.get('content'),
        is_public=data.get('is_public', True),
        allow_comments=data.get('allow_comments', True),
        author_id=user_id
    )
    db.session.add(new_article)
    db.session.commit()
    return jsonify(new_article.to_dict(current_user_id=user_id)), 201

@articles_bp.route('/<int:id>', methods=['GET'])
@jwt_required()
def get_article(id):
    user_id = int(get_jwt_identity())
    article = Article.query.get_or_404(id)
    
    if article.author_id != user_id:
        if not article.is_public:
            return jsonify({'error': 'Unauthorized. Article is private.'}), 403
            
        friendship = Friendship.query.filter(
            ((Friendship.requester_id == user_id) & (Friendship.receiver_id == article.author_id)) |
            ((Friendship.requester_id == article.author_id) & (Friendship.receiver_id == user_id)),
            Friendship.status == 'accepted'
        ).first()
        if not friendship:
            return jsonify({'error': 'Unauthorized. Need to be friends.'}), 403
            
    return jsonify(article.to_dict(current_user_id=user_id)), 200

@articles_bp.route('/<int:id>', methods=['PUT', 'POST'])
@jwt_required()
def update_article(id):
    user_id = int(get_jwt_identity())
    article = Article.query.get_or_404(id)
    
    if article.author_id != user_id:
        return jsonify({'error': 'Unauthorized'}), 403
        
    data = request.get_json()
    if 'title' in data: article.title = data['title']
    if 'content' in data: article.content = data['content']
    if 'is_public' in data: article.is_public = data['is_public']
    if 'allow_comments' in data: article.allow_comments = data['allow_comments']
    
    db.session.commit()
    return jsonify(article.to_dict(current_user_id=user_id)), 200

@articles_bp.route('/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_article(id):
    user_id = int(get_jwt_identity())
    article = Article.query.get_or_404(id)
    
    if article.author_id != user_id:
        return jsonify({'error': 'Unauthorized'}), 403
        
    db.session.delete(article)
    db.session.commit()
    return jsonify({'message': 'Deleted'}), 200

@articles_bp.route('/<int:id>/like', methods=['POST'])
@jwt_required()
def toggle_like(id):
    user_id = int(get_jwt_identity())
    article = Article.query.get_or_404(id)
    
    # Check permissions
    if article.author_id != user_id:
        if not article.is_public:
            return jsonify({'error': 'Unauthorized. Article is private.'}), 403
            
        friendship = Friendship.query.filter(
            ((Friendship.requester_id == user_id) & (Friendship.receiver_id == article.author_id)) |
            ((Friendship.requester_id == article.author_id) & (Friendship.receiver_id == user_id)),
            Friendship.status == 'accepted'
        ).first()
        if not friendship:
            return jsonify({'error': 'Unauthorized. Need to be friends.'}), 403

    existing_like = ArticleLike.query.filter_by(user_id=user_id, article_id=id).first()
    if existing_like:
        db.session.delete(existing_like)
        liked = False
    else:
        new_like = ArticleLike(user_id=user_id, article_id=id)
        db.session.add(new_like)
        liked = True
        
    db.session.commit()
    return jsonify({'liked': liked, 'likes_count': article.likes.count()}), 200

@articles_bp.route('/<int:id>/comments', methods=['POST'])
@jwt_required()
def add_comment(id):
    user_id = int(get_jwt_identity())
    article = Article.query.get_or_404(id)
    
    if not article.allow_comments:
        return jsonify({'error': 'Comments disabled'}), 403
        
    # Check permissions
    if article.author_id != user_id:
        if not article.is_public:
            return jsonify({'error': 'Unauthorized. Article is private.'}), 403
            
        friendship = Friendship.query.filter(
            ((Friendship.requester_id == user_id) & (Friendship.receiver_id == article.author_id)) |
            ((Friendship.requester_id == article.author_id) & (Friendship.receiver_id == user_id)),
            Friendship.status == 'accepted'
        ).first()
        if not friendship:
            return jsonify({'error': 'Unauthorized. Need to be friends.'}), 403

    data = request.get_json()
    content = data.get('content')
    if not content:
        return jsonify({'error': 'Content required'}), 400
        
    new_comment = Comment(content=content, author_id=user_id, article_id=id)
    db.session.add(new_comment)
    db.session.commit()
    
    return jsonify(new_comment.to_dict()), 201

@articles_bp.route('/<int:id>/comments/<int:cid>', methods=['DELETE'])
@jwt_required()
def delete_comment(id, cid):
    user_id = int(get_jwt_identity())
    comment = Comment.query.get_or_404(cid)
    
    # Only author of comment or author of article can delete
    if comment.author_id != user_id and comment.article.author_id != user_id:
        return jsonify({'error': 'Unauthorized'}), 403
        
    db.session.delete(comment)
    db.session.commit()
    return jsonify({'message': 'Deleted'}), 200
