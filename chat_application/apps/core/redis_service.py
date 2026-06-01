import redis
from django.conf import settings
import json
import logging

logger = logging.getLogger(__name__)


class RedisService:
    def __init__(self):
        self.redis_url = settings.REDIS_URL
        self.client = redis.from_url(self.redis_url)

    def set(self, key, value, ttl=None):
        try:
            if isinstance(value, dict):
                value = json.dumps(value)

            if ttl:
                self.client.setex(key, ttl, value)
            else:
                self.client.set(key, value)

            return True
        except Exception as e:
            logger.error(f"Error setting Redis key {key}: {e}")
            return False

    def get(self, key):
        try:
            value = self.client.get(key)
            if value:
                try:
                    return json.loads(value.decode('utf-8'))
                except:
                    return value.decode('utf-8')
            return None
        except Exception as e:
            logger.error(f"Error getting Redis key {key}: {e}")
            return None

    def delete(self, key):
        try:
            self.client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Error deleting Redis key {key}: {e}")
            return False

    def exists(self, key):
        try:
            return self.client.exists(key) > 0
        except Exception as e:
            logger.error(f"Error checking Redis key {key}: {e}")
            return False

    def increment(self, key, amount=1):
        try:
            return self.client.incr(key, amount)
        except Exception as e:
            logger.error(f"Error incrementing Redis key {key}: {e}")
            return 0

    def decrement(self, key, amount=1):
        try:
            return self.client.decr(key, amount)
        except Exception as e:
            logger.error(f"Error decrementing Redis key {key}: {e}")
            return 0

    def append_to_list(self, key, value, max_size=None):
        try:
            if isinstance(value, dict):
                value = json.dumps(value)

            self.client.rpush(key, value)

            if max_size:
                self.client.ltrim(key, -max_size, -1)

            return True
        except Exception as e:
            logger.error(f"Error appending to Redis list {key}: {e}")
            return False

    def get_list(self, key, start=0, end=-1):
        try:
            values = self.client.lrange(key, start, end)
            result = []
            for value in values:
                try:
                    result.append(json.loads(value.decode('utf-8')))
                except:
                    result.append(value.decode('utf-8'))
            return result
        except Exception as e:
            logger.error(f"Error getting Redis list {key}: {e}")
            return []

    def clear_pattern(self, pattern):
        try:
            keys = self.client.keys(pattern)
            if keys:
                self.client.delete(*keys)
            return len(keys)
        except Exception as e:
            logger.error(f"Error clearing Redis pattern {pattern}: {e}")
            return 0

    def get_ttl(self, key):
        try:
            return self.client.ttl(key)
        except Exception as e:
            logger.error(f"Error getting TTL for Redis key {key}: {e}")
            return -1

    def add_to_set(self, key, *values):
        try:
            return self.client.sadd(key, *values)
        except Exception as e:
            logger.error(f"Error adding to Redis set {key}: {e}")
            return 0

    def get_set(self, key):
        try:
            values = self.client.smembers(key)
            return [v.decode('utf-8') if isinstance(v, bytes) else v for v in values]
        except Exception as e:
            logger.error(f"Error getting Redis set {key}: {e}")
            return []

    def is_member(self, key, value):
        try:
            return self.client.sismember(key, value)
        except Exception as e:
            logger.error(f"Error checking Redis set membership {key}: {e}")
            return False

    def remove_from_set(self, key, *values):
        try:
            return self.client.srem(key, *values)
        except Exception as e:
            logger.error(f"Error removing from Redis set {key}: {e}")
            return 0

    def get_all_keys(self, pattern='*'):
        try:
            return self.client.keys(pattern)
        except Exception as e:
            logger.error(f"Error getting Redis keys {pattern}: {e}")
            return []

    def flush_db(self):
        try:
            self.client.flushdb()
            return True
        except Exception as e:
            logger.error(f"Error flushing Redis: {e}")
            return False

redis_service = RedisService()