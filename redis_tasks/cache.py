import json
import os
from redis_tasks.trending import record_view

CACHE_TTL = 60


def cache_key(event_id):
    return f"event:{event_id}:cache"


def invalidate_event(client, event_id):
    return client.delete(cache_key(event_id))


def load_event(event_id):
    import psycopg
    from psycopg.rows import dict_row
    from pymongo import MongoClient

    # PostgreSQL stores the event, venue and ticket details.
    with psycopg.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5433"),
        dbname=os.getenv("PGDATABASE", "event_ticketing"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.environ["PGPASSWORD"],
        connect_timeout=5,
        row_factory=dict_row,
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT e.event_id, e.event_name, e.category, e.event_date,
                       e.status, v.venue_name, v.location
                FROM events e JOIN venues v ON e.venue_id = v.venue_id
                WHERE e.event_id = %s
            """, (event_id,))
            event = cursor.fetchone()
            if event is None:
                return None
            cursor.execute("""
                SELECT ticket_type_id, ticket_name, price, available_quantity
                FROM ticket_types WHERE event_id = %s ORDER BY ticket_type_id
            """, (event_id,))
            event["tickets"] = cursor.fetchall()
    print(f"DATABASE RETRIEVAL: PostgreSQL event {event_id}")

    # MongoDB stores flexible content for the same event ID.
    with MongoClient(os.getenv("MONGO_URL", "mongodb://localhost:27017"),
                     serverSelectionTimeoutMS=5000) as mongo:
        content = mongo[os.getenv("MONGO_DATABASE", "event_ticketing")][
            "event_content"].find_one({"eventId": event_id}, {"_id": 0})
    if content is None:
        raise LookupError(f"MongoDB content missing for event {event_id}; run sample_data.js")
    event["content"] = content
    print(f"DATABASE RETRIEVAL: MongoDB event {event_id}")
    return event


def get_event(client, event_id, loader=load_event):
    key = cache_key(event_id)
    cached = client.get(key)
    if cached is not None:
        print(f"CACHE HIT: {key}")
        event = json.loads(cached)
    else:
        print(f"CACHE MISS: {key}")
        event = loader(event_id)
        if event is None:
            return None
        # Convert timestamps and Decimal prices to strings for JSON.
        encoded = json.dumps(event, default=str)
        client.setex(key, CACHE_TTL, encoded)
        print(f"CACHE POPULATED: {key} (TTL {CACHE_TTL} seconds)")
        event = json.loads(encoded)

    score = record_view(client, event_id)
    print(f"TRENDING: event:{event_id} now has {int(score)} views")
    return event
