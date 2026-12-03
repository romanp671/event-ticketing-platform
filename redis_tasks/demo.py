import json
from redis_tasks.cache import cache_key, get_event, invalidate_event
from redis_tasks.trending import redis_connection, top_trending, TRENDING_KEY


def main():
    client = redis_connection()
    print("Redis connection:", client.ping())
    event_id = 101
    # Reset just the chosen cache key, not the entire Redis database.
    invalidate_event(client, event_id)
    member = f"event:{event_id}"
    before = client.zscore(TRENDING_KEY, member) or 0

    print("\n--- First request ---")
    first = get_event(client, event_id)
    if first is None:
        raise RuntimeError("Event 101 missing from PostgreSQL; load sample data first")
    print(json.dumps(first, indent=2))
    ttl = client.ttl(cache_key(event_id))
    print("Remaining TTL:", ttl, "seconds")
    assert 0 < ttl <= 60, "Expected an expiring cache key"

    print("\n--- Second request ---")
    second = get_event(client, event_id)
    assert first == second, "Cached response differs"
    after = client.zscore(TRENDING_KEY, member)
    assert after == before + 2, "Expected two additional views (run without concurrent views)"
    print("PASS: same data returned; two views recorded")

    print("\n--- View other events ---")
    for other_id in [102, 103, 104, 105, 106, 103, 105, 105]:
        if get_event(client, other_id) is None:
            raise RuntimeError(f"Missing PostgreSQL event {other_id}")

    print("\n--- Top 10 Trending Events ---")
    for rank, event in enumerate(top_trending(client), 1):
        print(f"{rank}. event:{event['event_id']} - {event['views']} views")
    print("PASS: Redis cache and trending demonstration completed")


if __name__ == "__main__":
    main()
