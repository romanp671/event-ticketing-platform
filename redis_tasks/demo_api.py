from fastapi import FastAPI, HTTPException
from redis_tasks.cache import get_event
from redis_tasks.trending import redis_connection, top_trending

# Standalone demo only; merge these handlers into the team's app as needed.
app = FastAPI(title="Event Cache and Trending Demo")


@app.get("/events/{event_id}")
def event_details(event_id: int):
    with redis_connection() as client:
        event = get_event(client, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@app.get("/trending")
def trending():
    with redis_connection() as client:
        return top_trending(client)
