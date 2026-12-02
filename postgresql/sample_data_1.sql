-- Run once, after schema.sql, on the empty project database.
-- All names, events, orders and payments are fictional demonstration data.
BEGIN;

-- IDs 1-3 are customers used by the MongoDB review examples.
-- Password fields are deliberately nonfunctional demo placeholders, not real hashes.
INSERT INTO users (full_name, email, password_hash, role) VALUES
('Alex Morgan', 'alex@example.com', 'demo-account-disabled', 'customer'),
('Jordan Lee', 'jordan@example.com', 'demo-account-disabled', 'customer'),
('Taylor Smith', 'taylor@example.com', 'demo-account-disabled', 'customer'),
('Casey Brown', 'casey@example.com', 'demo-account-disabled', 'customer'),
('Event Admin', 'admin@example.com', 'demo-account-disabled', 'admin');

INSERT INTO venues (venue_name, location, capacity) VALUES
('Community Arena', 'Lancaster, CA', 500),
('Conference Center', 'Palmdale, CA', 300),
('University Hall', 'Northridge, CA', 200);

-- Event IDs start at 101 to match the MongoDB document design.
INSERT INTO events (venue_id, event_name, category, event_date) VALUES
(1, 'Music Festival', 'concert', '2026-12-15 18:00:00'),
(2, 'Technology Conference', 'conference', '2026-12-18 09:00:00'),
(1, 'Basketball Game', 'sport', '2026-12-20 17:00:00'),
(3, 'University Career Fair', 'university', '2026-12-21 10:00:00'),
(3, 'Python Workshop', 'workshop', '2026-12-22 13:00:00'),
(2, 'Community Gathering', 'community', '2026-12-23 12:00:00');

INSERT INTO ticket_types (event_id, ticket_name, price, total_quantity, available_quantity) VALUES
(101, 'General Admission', 30.00, 200, 200),
(101, 'VIP', 60.00, 50, 50),
(102, 'General Admission', 45.00, 150, 150),
(103, 'General Admission', 20.00, 250, 250),
(104, 'General Admission', 10.00, 100, 100),
(105, 'General Admission', 25.00, 40, 40),
(106, 'General Admission', 5.00, 100, 100);

INSERT INTO orders (user_id, order_date, status) VALUES
(1, '2026-10-20 10:00:00', 'completed'),
(2, '2026-11-01 11:00:00', 'completed'),
(3, '2026-11-05 12:00:00', 'completed'),
(1, '2026-11-08 13:00:00', 'completed'),
(4, '2026-11-15 14:00:00', 'completed'),
(2, '2026-11-25 15:00:00', 'completed');

-- Order 1 contains two ticket types; ticket type 1 appears in several orders.
INSERT INTO order_items (order_id, ticket_type_id, quantity, unit_price) VALUES
(1, 1, 2, 30.00),
(1, 2, 1, 60.00),
(2, 3, 3, 45.00),
(3, 4, 4, 20.00),
(4, 1, 3, 30.00),
(5, 5, 2, 10.00),
(6, 6, 1, 25.00),
(6, 1, 1, 30.00);

-- Compute one simulated payment per order from the order items.
INSERT INTO payments (order_id, amount, payment_method, payment_status, payment_date)
SELECT o.order_id, SUM(oi.quantity * oi.unit_price), 'simulated', 'paid', o.order_date
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY o.order_id, o.order_date;

-- Set remaining inventory to the original capacity minus tickets already sold.
UPDATE ticket_types t
SET available_quantity = total_quantity - COALESCE((
    SELECT SUM(oi.quantity)
    FROM order_items oi
    JOIN orders o ON oi.order_id = o.order_id
    JOIN payments p ON o.order_id = p.order_id
    WHERE oi.ticket_type_id = t.ticket_type_id
      AND o.status = 'completed' AND p.payment_status = 'paid'
), 0);
COMMIT;
