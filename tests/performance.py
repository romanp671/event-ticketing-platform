import csv
import io
import json
import statistics
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path

import redis
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Allow running this script from the project root with py tests/performance.py.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from redis_tasks.cache import get_event, load_event, cache_key, invalidate_event
from redis_tasks.trending import record_view

EVENT_ID = 101
RUNS = 10
OUTPUT = Path(__file__).resolve().parent


def without_cache(client):
    event = load_event(EVENT_ID)
    if event is None:
        raise RuntimeError("Event 101 is missing")
    # Match the JSON-compatible response and view update of get_event.
    event = json.loads(json.dumps(event, default=str))
    record_view(client, EVENT_ID)
    return event


def unexpected_load(event_id):
    raise RuntimeError(f"Cache miss during cached trial for event {event_id}")


def measure(action):
    # Suppress diagnostic printing in both timed paths.
    with redirect_stdout(io.StringIO()):
        start = time.perf_counter()
        result = action()
        elapsed = (time.perf_counter() - start) * 1000
    return result, elapsed


def summarize(values):
    return [min(values), max(values), statistics.mean(values),
            statistics.median(values)]


def main():
    # Use a separate local Redis logical database for benchmark views/cache.
    # Normal demo/app data remains in database 0.
    with redis.Redis(host="127.0.0.1", port=6379, db=15,
                     decode_responses=True) as client:
        client.ping()
        invalidate_event(client, EVENT_ID)
        # Warm both paths before timing; do not count warmups as trials.
        with redirect_stdout(io.StringIO()):
            baseline = without_cache(client)
            warmed = get_event(client, EVENT_ID)
        if baseline != warmed:
            raise RuntimeError("Database and cached responses differ")

        rows = []
        for i in range(1, RUNS + 1):
            direct, database_ms = measure(lambda: without_cache(client))
            # Refresh outside the timed section if the TTL is nearly over.
            if client.ttl(cache_key(EVENT_ID)) <= 1:
                invalidate_event(client, EVENT_ID)
                with redirect_stdout(io.StringIO()):
                    get_event(client, EVENT_ID)
            cached, redis_ms = measure(
                lambda: get_event(client, EVENT_ID, loader=unexpected_load))
            if direct != cached:
                raise RuntimeError("Responses differ; stop concurrent event updates and retry")
            rows.append((i, database_ms, redis_ms))
            print(f"Run {i:2}: Database {database_ms:9.3f} ms | Redis {redis_ms:9.3f} ms")
        invalidate_event(client, EVENT_ID)

    database = summarize([row[1] for row in rows])
    cached = summarize([row[2] for row in rows])
    labels = ["Minimum", "Maximum", "Average", "Median"]

    with (OUTPUT / "performance_results.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["run", "database_ms", "redis_ms"])
        writer.writerows(rows)

    lines = ["Event 101 - Music Festival", f"Measured trials per method: {RUNS}",
             "Local Python event retrieval; excludes HTTP and warmup.",
             "Both methods include JSON normalization and a Redis view update.",
             "Benchmark uses Redis logical DB 15.", "",
             f"{'Metric':<12}{'Database (ms)':>16}{'Redis (ms)':>16}"]
    for label, a, b in zip(labels, database, cached):
        lines.append(f"{label:<12}{a:16.3f}{b:16.3f}")
    if cached[2] > 0:
        lines.append(f"\nAverage speedup (database / Redis): {database[2] / cached[2]:.2f}x")
    if database[2] > 0:
        lines.append(f"Average latency reduction: {(1 - cached[2] / database[2]) * 100:.2f}%")
    summary = "\n".join(lines)
    (OUTPUT / "performance_summary.txt").write_text(summary + "\n", encoding="utf-8")
    print("\n" + summary)

    fig, ax = plt.subplots(figsize=(9, 4.8))
    x = range(len(labels))
    bars1 = ax.bar([i - 0.19 for i in x], database, 0.38, label="Without caching")
    bars2 = ax.bar([i + 0.19 for i in x], cached, 0.38, label="Redis cache hit")
    ax.set_xticks(list(x), labels)
    ax.set_ylabel("Response time (ms)")
    ax.set_title(f"Event 101 retrieval performance ({RUNS} trials per method)")
    ax.bar_label(bars1, fmt="%.3f", padding=3, fontsize=8)
    ax.bar_label(bars2, fmt="%.3f", padding=3, fontsize=8)
    ax.margins(y=0.23)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUTPUT / "performance_comparison.png", dpi=200)
    plt.close(fig)
    print("\nSaved performance_results.csv, performance_summary.txt and performance_comparison.png in tests/.")


if __name__ == "__main__":
    main()
