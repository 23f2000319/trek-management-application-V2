from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from extensions import db
from models.user import User
from routes.decorators import role_required

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    """Self-registration for Trekkers (role='user') only."""
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    phone = (data.get("phone") or "").strip()

    if not name or not email or len(password) < 6:
        return jsonify({"error": "Name, valid email, and password (min 6 chars) are required."}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email is already registered."}), 409

    user = User(name=name, email=email, role="user", phone=phone)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return jsonify({"message": "Registration successful.", "access_token": token, "user": user.to_dict()}), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password."}), 401
    if user.is_blacklisted:
        return jsonify({"error": "Your account has been blacklisted. Contact Admin."}), 403
    if not user.is_active:
        return jsonify({"error": "Your account is deactivated. Contact Admin."}), 403

    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return jsonify({"access_token": token, "user": user.to_dict()}), 200


@auth_bp.get("/me")
@role_required("admin", "staff", "user")
def me(current_user):
    return jsonify({"user": current_user.to_dict()}), 200


@auth_bp.put("/profile")
@role_required("admin", "staff", "user")
def update_profile(current_user):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    phone = (data.get("phone") or "").strip()
    bio = (data.get("bio") or "").strip()
    new_password = data.get("password") or ""

    if name:
        current_user.name = name
    current_user.phone = phone
    current_user.bio = bio
    if new_password:
        if len(new_password) < 6:
            return jsonify({"error": "New password must be at least 6 characters."}), 400
        current_user.set_password(new_password)

    db.session.commit()
    return jsonify({"message": "Profile updated.", "user": current_user.to_dict()}), 200
