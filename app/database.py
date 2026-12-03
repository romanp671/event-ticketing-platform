import os
from contextlib import contextmanager
import psycopg
from psycopg.rows import dict_row
from pymongo import MongoClient


@contextmanager
def postgres():
    # Commits on success and rolls back if an exception occurs.
    with psycopg.connect(
        host=os.getenv('PGHOST', '127.0.0.1'),
        port=os.getenv('PGPORT', '5433'),
        dbname=os.getenv('PGDATABASE', 'event_ticketing'),
        user=os.getenv('PGUSER', 'postgres'),
        password=os.environ['PGPASSWORD'],
        connect_timeout=5, row_factory=dict_row,
    ) as connection:
        yield connection


@contextmanager
def event_content():
    with MongoClient(os.getenv('MONGO_URL', 'mongodb://127.0.0.1:27017'),
                     serverSelectionTimeoutMS=5000) as client:
        yield client[os.getenv('MONGO_DATABASE', 'event_ticketing')]['event_content']
