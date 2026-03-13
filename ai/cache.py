import json
import os
import time

import redis

_memory_cache = {}
_use_redis = True
_redis_client = None


def _init_redis():
    global _use_redis, _redis_client

    redis_url = os.getenv("REDIS_URL")
    if redis_url:
        _redis_client = redis.Redis.from_url(redis_url)
    else:
        _redis_client = redis.Redis(host="localhost", port=6379, db=0)

    try:
        _redis_client.ping()
    except Exception:
        _use_redis = False


def _memory_get(key):
    entry = _memory_cache.get(key)
    if not entry:
        return None

    expires_at, value = entry
    if expires_at and expires_at < time.time():
        _memory_cache.pop(key, None)
        return None

    return value


def _memory_setex(key, ttl, value):
    _memory_cache[key] = (time.time() + ttl, value)


_init_redis()


def get_cached_answer(key):
    global _use_redis
    if _use_redis and _redis_client is not None:
        try:
            data = _redis_client.get(key)
        except Exception:
            _use_redis = False
            data = None
    else:
        data = _memory_get(key)

    if data:
        if isinstance(data, bytes):
            data = data.decode("utf-8")
        return json.loads(data)

    return None


def set_cached_answer(key, value):
    global _use_redis
    payload = json.dumps(value)

    if _use_redis and _redis_client is not None:
        try:
            _redis_client.setex(key, 3600, payload)
            return
        except Exception:
            _use_redis = False

    _memory_setex(key, 3600, payload)
