import hashlib
import json
import asyncio
from typing import Any

try:
    import redis.asyncio as redis
except ImportError:
    redis = None

from app.core.config import settings

try:
    from app.core.logging import get_logger
    logger = get_logger(__name__)
except Exception:
    import logging
    logger = logging.getLogger(__name__)

_ACCESS_TTL_SECONDS = settings.access_token_expire_minutes * 60
_REFRESH_TTL_SECONDS = settings.refresh_token_expire_days * 86400
_LLM_CACHE_TTL_SECONDS = 6 * 3600

_KEYSPACE_NOTIFY = "+keyspace notifications:KE1"

_redis_pool: redis.ConnectionPool | None = None
_redis_client: redis.Redis | None = None
_pubsub_tasks: list[asyncio.Task] = []
_pubsub_stop_event: asyncio.Event | None = None


async def get_redis() -> redis.Redis:
    global _redis_client, _redis_pool
    if _redis_client is None:
        _redis_pool = redis.ConnectionPool.from_url(
            settings.redis_url,
            max_connections=20,
            decode_responses=True,
        )
        _redis_client = redis.Redis(connection_pool=_redis_pool)
        logger.info("redis_connected", url=settings.redis_url)
    return _redis_client


async def close_redis():
    global _redis_client, _redis_pool, _pubsub_tasks, _pubsub_stop_event
    if _pubsub_stop_event:
        _pubsub_stop_event.set()
    for task in _pubsub_tasks:
        task.cancel()
    _pubsub_tasks.clear()
    if _redis_client:
        await _redis_client.aclose()
        _redis_client = None
    if _redis_pool:
        await _redis_pool.disconnect()
        _redis_pool = None
    logger.info("redis_disconnected")


# ── TOKEN STORE ──────────────────────────────────────────────────────────────
# Keys:  access:token:<jti>  -> user_id  (TTL = access token expiry)
#        refresh:token:<jti> -> user_id  (TTL = refresh token expiry)
#        user:tokens:<user_id> -> SET of active token JTIs  (TTL = max token life)

def _access_key(jti: str) -> str:
    return f"access:token:{jti}"


def _refresh_key(jti: str) -> str:
    return f"refresh:token:{jti}"


def _user_tokens_key(user_id: str) -> str:
    return f"user:tokens:{user_id}"


async def store_token(jti: str, user_id: str, token_type: str = "access") -> None:
    r = await get_redis()
    ttl = _ACCESS_TTL_SECONDS if token_type == "access" else _REFRESH_TTL_SECONDS
    key = _access_key(jti) if token_type == "access" else _refresh_key(jti)

    await r.setex(key, ttl, user_id)
    await r.sadd(_user_tokens_key(user_id), f"{token_type}:{jti}")
    await r.expire(_user_tokens_key(user_id), ttl)
    logger.debug("token_stored", jti=jti, user_id=user_id, ttl=ttl)


async def revoke_token(jti: str, token_type: str = "access") -> None:
    r = await get_redis()
    key = _access_key(jti) if token_type == "access" else _refresh_key(jti)
    await r.delete(key)
    logger.debug("token_revoked", jti=jti, token_type=token_type)


async def revoke_user_tokens(user_id: str) -> None:
    r = await get_redis()
    token_set_key = _user_tokens_key(user_id)
    tokens = await r.smembers(token_set_key)
    if tokens:
        pipe = r.pipeline()
        for t in tokens:
            parts = t.split(":", 1)
            if len(parts) == 2:
                key = _access_key(parts[1]) if parts[0] == "access" else _refresh_key(parts[1])
                pipe.delete(key)
        pipe.delete(token_set_key)
        await pipe.execute()
    logger.info("all_user_tokens_revoked", user_id=user_id)


async def is_token_revoked(jti: str, token_type: str = "access") -> bool:
    r = await get_redis()
    key = _access_key(jti) if token_type == "access" else _refresh_key(jti)
    return await r.exists(key) == 0


# ── LLM CACHE ─────────────────────────────────────────────────────────────────
# Key:  llm:cache:<hash(patient_id + normalized_query + days_range)>
# TTL:  6 hours

def _llm_cache_key(patient_id: str, query: str, days: int) -> str:
    normalized = query.lower().strip()
    raw = f"{patient_id}:{normalized}:{days}"
    h = hashlib.sha256(raw.encode()).hexdigest()[:32]
    return f"llm:cache:{h}"


async def get_llm_cached_response(patient_id: str, query: str, days: int = 7) -> str | None:
    r = await get_redis()
    key = _llm_cache_key(patient_id, query, days)
    cached = await r.get(key)
    if cached:
        logger.debug("llm_cache_hit", key=key)
        return cached
    return None


async def set_llm_cached_response(patient_id: str, query: str, days: int, response: str) -> None:
    r = await get_redis()
    key = _llm_cache_key(patient_id, query, days)
    await r.setex(key, _LLM_CACHE_TTL_SECONDS, response)
    logger.debug("llm_cache_set", key=key, ttl=_LLM_CACHE_TTL_SECONDS)


async def invalidate_llm_cache(patient_id: str) -> None:
    r = await get_redis()
    cursor = 0
    pattern = "llm:cache:*"
    deleted = 0
    while True:
        cursor, keys = await r.scan(cursor=cursor, match=pattern, count=100)
        if keys:
            pipe = r.pipeline()
            for k in keys:
                pipe.get(k)
            vals = await pipe.execute()
            for k, v in zip(keys, vals):
                if v and patient_id in v:
                    await r.delete(k)
                    deleted += 1
        if cursor == 0:
            break
    logger.info("llm_cache_invalidated", patient_id=patient_id, deleted_keys=deleted)


# ── PUB/SUB ───────────────────────────────────────────────────────────────────
# Channel per patient:  glucose:<patient_id>
# Publish glucose reading JSON with value, timestamp, alert

async def publish_glucose_reading(patient_id: str, reading: dict[str, Any]) -> None:
    r = await get_redis()
    channel = f"glucose:{patient_id}"
    payload = json.dumps(reading, default=str)
    await r.publish(channel, payload)
    logger.debug("glucose_published", channel=channel)


async def start_pubsub_listener(
    patient_id: str,
    callback: callable,
    stop_event: asyncio.Event,
) -> None:
    r = await get_redis()
    pubsub = r.pubsub()
    channel = f"glucose:{patient_id}"
    await pubsub.subscribe(channel)
    logger.debug("pubsub_subscribed", channel=channel)

    try:
        while not stop_event.is_set():
            msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if msg and msg["type"] == "message":
                try:
                    data = json.loads(msg["data"])
                    await callback(data)
                except Exception as e:
                    logger.error("pubsub_callback_error", error=str(e))
    finally:
        await pubsub.unsubscribe(channel)
        await pubsub.close()
        logger.debug("pubsub_unsubscribed", channel=channel)


def start_pubsub_background(patient_id: str, callback: callable) -> asyncio.Task:
    global _pubsub_tasks, _pubsub_stop_event
    if _pubsub_stop_event is None:
        _pubsub_stop_event = asyncio.Event()
    task = asyncio.create_task(start_pubsub_listener(patient_id, callback, _pubsub_stop_event))
    _pubsub_tasks.append(task)
    return task


def stop_all_pubsub():
    global _pubsub_stop_event
    if _pubsub_stop_event:
        _pubsub_stop_event.set()