import json
import redis
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager

db = SQLAlchemy()
jwt = JWTManager()


class CacheHelper:
    """Thin Redis wrapper with safe fallback if Redis is not running locally."""

    def __init__(self):
        self.client = None
        self.ttl = 120

    def init_app(self, app):
        self.ttl = app.config.get("CACHE_TTL_SECONDS", 120)
        try:
            self.client = redis.Redis.from_url(
                app.config["REDIS_URL"], decode_responses=True, socket_connect_timeout=1
            )
            self.client.ping()
        except Exception:
            self.client = None

    def get_json(self, key):
        if not self.client:
            return None
        try:
            raw = self.client.get(key)
            return json.loads(raw) if raw else None
        except Exception:
            return None

    def set_json(self, key, value, ttl=None):
        if not self.client:
            return False
        try:
            self.client.setex(key, ttl or self.ttl, json.dumps(value))
            return True
        except Exception:
            return False

    def delete_pattern(self, pattern):
        if not self.client:
            return
        try:
            keys = self.client.keys(pattern)
            if keys:
                self.client.delete(*keys)
        except Exception:
            pass


cache = CacheHelper()
