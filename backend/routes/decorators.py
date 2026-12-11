from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from extensions import db
from models.user import User


def get_current_user():
    identity = get_jwt_identity()
    if identity is None:
        return None
    return db.session.get(User, int(identity))


def role_required(*roles):
    """Decorator enforcing JWT auth, active/non-blacklisted status, and role membership."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = get_current_user()
            if not user:
                return jsonify({"error": "User not found."}), 401
            if user.is_blacklisted:
                return jsonify({"error": "Account is blacklisted."}), 403
            if not user.is_active:
                return jsonify({"error": "Account is deactivated."}), 403
            if roles and user.role not in roles:
                return jsonify({"error": "Insufficient permissions."}), 403
            return fn(user, *args, **kwargs)

        return wrapper

    return decorator
