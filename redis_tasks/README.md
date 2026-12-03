
# Redis - Part C

## Overview

Redis is used to cache event information and track
trending events for the ticketing platform.

## Files

- cache.py - Handles event caching and database retrieval.
- trending.py - Tracks event views using a sorted set.
- demo.py - Tests the cache and trending functionality.
- demo_api.py - Demonstrates the Redis features using FastAPI.
- requirements-redis.txt - Required Python libraries.
- demo_results.txt - Results from testing Redis.

## Event Cache

- Redis checks if the requested event is already cached.
- If the event is not cached, information is retrieved
  from PostgreSQL and MongoDB.
- The combined information is stored in Redis.
- Cached information expires after 60 seconds.
- Additional requests can retrieve the cached information
  without querying PostgreSQL or MongoDB again.

## Trending Events

- A Redis sorted set stores event popularity.
- Each event view increases its score.
- Events are ranked from highest to lowest views.
- The application retrieves up to 10 trending events.

## Testing Results

- Redis connection was successful.
- Cache miss was demonstrated.
- PostgreSQL and MongoDB retrieval was successful.
- Event information was successfully cached.
- Cache hit was demonstrated.
- TTL was set to 60 seconds.
- Event popularity scores were updated.
- Trending events were retrieved successfully.

## Trending Results

- Python Workshop - 6 views
- Basketball Game - 4 views
- Music Festival - 4 views
- Community Gathering - 2 views
- University Career Fair - 2 views
- Technology Conference - 2 views

## Database Integration

PostgreSQL stores the main event information.
MongoDB stores additional event content.
Redis caches the combined information and tracks views.

Both Redis use cases were successfully tested locally.
