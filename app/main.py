import hashlib
import os
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

import psycopg
from fastapi import FastAPI, HTTPException, Header, Depends
from pydantic import BaseModel, Field
from pymongo.errors import PyMongoError
from redis.exceptions import RedisError
from app.database import postgres, event_content
from redis_tasks.cache import get_event, invalidate_event
from redis_tasks.trending import redis_connection, top_trending

app = FastAPI(title='Event Ticketing Platform', version='1.0')


class User(BaseModel):
    full_name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=150)
    password: str = Field(min_length=8, max_length=128)


class Order(BaseModel):
    user_id: int = Field(gt=0)
    ticket_type_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class Review(BaseModel):
    user_id: int = Field(gt=0)
    rating: int = Field(ge=1, le=5)
    comment: str = Field(min_length=1, max_length=1000)


class Event(BaseModel):
    venue_id: int = Field(gt=0)
    event_name: str = Field(min_length=1, max_length=150)
    category: str = Field(min_length=1, max_length=50)
    event_date: datetime
    description: str = ''
    tags: list[str] = Field(default_factory=list)


class EventUpdate(BaseModel):
    status: Literal['scheduled', 'completed', 'cancelled']


class TicketType(BaseModel):
    event_id: int = Field(gt=0)
    ticket_name: str = Field(min_length=1, max_length=100)
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    total_quantity: int = Field(ge=0)


class TicketUpdate(BaseModel):
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    total_quantity: int = Field(ge=0)


def clear_cache(event_id):
    # SQL changes have already committed. Report a cache failure separately.
    try:
        with redis_connection() as client:
            invalidate_event(client, event_id)
        return True
    except RedisError:
        return False


def require_admin(x_admin_id: int = Header(...)):
    # Classroom demo only: this checks a role, not a verified identity.
    with postgres() as connection:
        user = connection.execute('SELECT role FROM users WHERE user_id = %s',
                                  (x_admin_id,)).fetchone()
    if not user or user['role'] != 'admin':
        raise HTTPException(403, 'Admin role required')
    return x_admin_id


def require_user(connection, user_id):
    if not connection.execute('SELECT 1 FROM users WHERE user_id = %s',
                              (user_id,)).fetchone():
        raise HTTPException(404, 'User not found')


@app.get('/')
def home():
    return {'message': 'Event Ticketing Platform', 'documentation': '/docs'}


@app.get('/events')
def events():
    with postgres() as connection:
        return connection.execute('''SELECT e.*, v.venue_name, v.location
            FROM events e JOIN venues v ON e.venue_id = v.venue_id
            ORDER BY e.event_date''').fetchall()


@app.get('/events/{event_id}')
def event_details(event_id: int):
    try:
        with redis_connection() as client:
            event = get_event(client, event_id)
    except LookupError:
        raise HTTPException(503, 'Event content has not been loaded in MongoDB')
    except (RedisError, psycopg.Error, PyMongoError):
        raise HTTPException(503, 'A database is unavailable')
    if event is None:
        raise HTTPException(404, 'Event not found')
    return event


@app.post('/users', status_code=201)
def create_user(user: User):
    # Store a salted password hash, never the plain password.
    salt = os.urandom(16)
    digest = hashlib.scrypt(user.password.encode(), salt=salt, n=16384, r=8, p=1)
    password_hash = f'scrypt${salt.hex()}${digest.hex()}'
    try:
        with postgres() as connection:
            return connection.execute('''INSERT INTO users (full_name, email, password_hash)
                VALUES (%s, %s, %s) RETURNING user_id, full_name, email, role''',
                (user.full_name, user.email.strip().lower(), password_hash)).fetchone()
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, 'Email already exists')


@app.post('/orders', status_code=201)
def purchase(order: Order):
    try:
        with postgres() as connection:
            require_user(connection, order.user_id)
            ticket = connection.execute('''SELECT t.event_id, e.status
                FROM ticket_types t JOIN events e ON e.event_id = t.event_id
                WHERE t.ticket_type_id = %s''', (order.ticket_type_id,)).fetchone()
            if not ticket:
                raise HTTPException(404, 'Ticket type not found')
            if ticket['status'] != 'scheduled':
                raise HTTPException(409, 'Event is not open for purchases')
            result = connection.execute('SELECT purchase_tickets(%s, %s, %s) AS order_id',
                (order.user_id, order.ticket_type_id, order.quantity)).fetchone()
        # Only invalidate AFTER the SQL transaction commits.
    except psycopg.errors.RaiseException as exc:
        raise HTTPException(409, str(exc.diag.message_primary))
    return {**result, 'status': 'completed', 'payment': 'simulated',
            'cache_invalidated': clear_cache(ticket['event_id'])}


@app.get('/users/{user_id}/orders')
def orders(user_id: int):
    with postgres() as connection:
        require_user(connection, user_id)
        return connection.execute('''SELECT o.order_id, o.order_date, o.status,
            e.event_name, t.ticket_name, oi.quantity, oi.unit_price,
            oi.quantity * oi.unit_price AS item_total
            FROM orders o JOIN order_items oi ON o.order_id = oi.order_id
            JOIN ticket_types t ON oi.ticket_type_id = t.ticket_type_id
            JOIN events e ON t.event_id = e.event_id
            WHERE o.user_id = %s ORDER BY o.order_date DESC, oi.order_item_id''',
            (user_id,)).fetchall()


@app.get('/events/{event_id}/content')
def content(event_id: int):
    with event_content() as collection:
        document = collection.find_one({'eventId': event_id}, {'_id': 0})
    if document is None:
        raise HTTPException(404, 'Event content not found')
    return document


@app.post('/events/{event_id}/reviews', status_code=201)
def add_review(event_id: int, review: Review):
    with postgres() as connection:
        require_user(connection, review.user_id)
        if not connection.execute('SELECT 1 FROM events WHERE event_id = %s', (event_id,)).fetchone():
            raise HTTPException(404, 'Event not found')
    entry = {'userId': review.user_id, 'rating': review.rating,
             'comment': review.comment, 'createdAt': datetime.now(timezone.utc)}
    with event_content() as collection:
        result = collection.update_one({'eventId': event_id}, {'$push': {'reviews': entry}})
    if not result.matched_count:
        raise HTTPException(404, 'Event content not found')
    return {'review': entry, 'cache_invalidated': clear_cache(event_id)}


@app.get('/trending')
def trending():
    with redis_connection() as client:
        return top_trending(client)


@app.post('/admin/events', status_code=201, dependencies=[Depends(require_admin)])
def create_event(event: Event):
    # Two databases do not share one transaction. Reconcile if SQL commit fails
    # after MongoDB writes; this prototype is not a distributed transaction.
    try:
        with postgres() as connection:
            row = connection.execute('''INSERT INTO events (venue_id, event_name, category, event_date)
                VALUES (%s, %s, %s, %s) RETURNING event_id, event_name''',
                (event.venue_id, event.event_name, event.category, event.event_date)).fetchone()
            with event_content() as collection:
                collection.update_one({'eventId': row['event_id']}, {'$setOnInsert': {
                    'title': event.event_name, 'description': event.description,
                    'tags': event.tags, 'reviews': []}}, upsert=True)
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(404, 'Venue not found')
    except PyMongoError:
        raise HTTPException(503, 'MongoDB write failed; SQL transaction rolled back')
    return row


@app.patch('/admin/events/{event_id}', dependencies=[Depends(require_admin)])
def update_event(event_id: int, event: EventUpdate):
    with postgres() as connection:
        row = connection.execute('UPDATE events SET status = %s WHERE event_id = %s RETURNING event_id, status',
                                 (event.status, event_id)).fetchone()
        if not row:
            raise HTTPException(404, 'Event not found')
    return {**row, 'cache_invalidated': clear_cache(event_id)}


@app.post('/admin/ticket-types', status_code=201, dependencies=[Depends(require_admin)])
def create_ticket_type(ticket: TicketType):
    try:
        with postgres() as connection:
            row = connection.execute('''INSERT INTO ticket_types
                (event_id, ticket_name, price, total_quantity, available_quantity)
                VALUES (%s, %s, %s, %s, %s) RETURNING *''',
                (ticket.event_id, ticket.ticket_name, ticket.price,
                 ticket.total_quantity, ticket.total_quantity)).fetchone()
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, 'Ticket type already exists')
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(404, 'Event not found')
    return {**row, 'cache_invalidated': clear_cache(ticket.event_id)}


@app.patch('/admin/ticket-types/{ticket_type_id}', dependencies=[Depends(require_admin)])
def update_ticket_type(ticket_type_id: int, ticket: TicketUpdate):
    with postgres() as connection:
        old = connection.execute('SELECT * FROM ticket_types WHERE ticket_type_id = %s FOR UPDATE',
                                 (ticket_type_id,)).fetchone()
        if not old:
            raise HTTPException(404, 'Ticket type not found')
        sold = old['total_quantity'] - old['available_quantity']
        if ticket.total_quantity < sold:
            raise HTTPException(409, 'Total quantity cannot be less than tickets already sold')
        row = connection.execute('''UPDATE ticket_types SET price = %s, total_quantity = %s,
            available_quantity = %s WHERE ticket_type_id = %s RETURNING *''',
            (ticket.price, ticket.total_quantity, ticket.total_quantity - sold, ticket_type_id)).fetchone()
    return {**row, 'cache_invalidated': clear_cache(row['event_id'])}


@app.get('/admin/inventory', dependencies=[Depends(require_admin)])
def inventory():
    with postgres() as connection:
        return connection.execute('''SELECT e.event_name, t.* FROM ticket_types t
            JOIN events e ON t.event_id = e.event_id ORDER BY t.event_id, t.ticket_type_id''').fetchall()


@app.get('/admin/sales', dependencies=[Depends(require_admin)])
def sales():
    with postgres() as connection:
        return connection.execute('''SELECT e.event_id, e.event_name,
            COALESCE(s.tickets_sold, 0) AS tickets_sold, COALESCE(s.revenue, 0) AS revenue
            FROM events e LEFT JOIN (
                SELECT t.event_id, SUM(oi.quantity) AS tickets_sold,
                       SUM(oi.quantity * oi.unit_price) AS revenue
                FROM order_items oi JOIN ticket_types t ON oi.ticket_type_id = t.ticket_type_id
                JOIN orders o ON oi.order_id = o.order_id JOIN payments p ON p.order_id = o.order_id
                WHERE o.status = 'completed' AND p.payment_status = 'paid'
                GROUP BY t.event_id
            ) s ON e.event_id = s.event_id ORDER BY revenue DESC, e.event_id''').fetchall()


@app.get('/admin/activity', dependencies=[Depends(require_admin)])
def activity():
    return trending()
