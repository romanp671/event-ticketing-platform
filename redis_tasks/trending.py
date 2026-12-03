import os

TRENDING_KEY = "events:trending"


def redis_connection():
    import redis
    return redis.Redis.from_url(
        os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        decode_responses=True,
    )


def record_view(client, event_id):
    return client.zincrby(TRENDING_KEY, 1, f"event:{event_id}")


def top_trending(client):
    results = client.zrevrange(TRENDING_KEY, 0, 9, withscores=True)
    return [{"event_id": int(member.split(":")[1]), "views": int(score)}
            for member, score in results]
