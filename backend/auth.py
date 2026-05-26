"""JWT authentication helpers."""
import functools
import os
from datetime import datetime, timedelta, timezone

import jwt
from flask import g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from models import User, db

JWT_SECRET = os.environ.get("JWT_SECRET", "chaincater-optiflow-jwt-secret-key-change-in-prod!")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = int(os.environ.get("JWT_EXPIRE_HOURS", "24"))


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    return check_password_hash(password_hash, password)


def create_token(user: User) -> str:
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRE_HOURS),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None


def get_token_from_request() -> str | None:
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:]
    return request.headers.get("X-Auth-Token")


def login_required(f):
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        token = get_token_from_request()
        if not token:
            return jsonify({"error": "未登录或令牌缺失"}), 401

        payload = decode_token(token)
        if not payload:
            return jsonify({"error": "令牌无效或已过期"}), 401

        user = User.query.get(int(payload["sub"]))
        if not user or not user.is_active:
            return jsonify({"error": "用户不存在或已禁用"}), 401

        g.current_user = user
        return f(*args, **kwargs)

    return decorated


def get_accessible_store_codes(user: User) -> list[str]:
    if user.role == "admin":
        from models import Store

        return [s.store_code for s in Store.query.filter_by(is_active=True).all()]
    return [s.store_code for s in user.stores if s.is_active]


def require_store_access(user: User, store_code: str) -> bool:
    return store_code in get_accessible_store_codes(user)


def resolve_store_id(user: User) -> tuple[str | None, tuple | None]:
    """Return (store_code, error_response) — error_response is (jsonify, status) tuple."""
    store_code = request.headers.get("X-Store-Id") or request.args.get("store_id")
    if not store_code:
        codes = get_accessible_store_codes(user)
        if len(codes) == 1:
            return codes[0], None
        return None, (jsonify({"error": "请选择门店 (X-Store-Id)"}), 400)

    if not require_store_access(user, store_code):
        return None, (jsonify({"error": f"无权访问门店 {store_code}"}), 403)

    return store_code, None
