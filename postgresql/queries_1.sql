-- Q1. Find all events at a particular venue (venue 1).
SELECT e.event_id, e.event_name, e.event_date, v.venue_name
FROM events e
JOIN venues v ON e.venue_id = v.venue_id
WHERE v.venue_id = 1
ORDER BY e.event_date;

-- Q2. Find all tickets purchased by a particular user (user 1).
SELECT u.full_name, o.order_id, e.event_name, t.ticket_name,
       oi.quantity, oi.unit_price, o.order_date
FROM users u
JOIN orders o ON u.user_id = o.user_id
JOIN order_items oi ON o.order_id = oi.order_id
JOIN ticket_types t ON oi.ticket_type_id = t.ticket_type_id
JOIN events e ON t.event_id = e.event_id
JOIN payments p ON o.order_id = p.order_id
WHERE u.user_id = 1 AND o.status = 'completed' AND p.payment_status = 'paid'
ORDER BY o.order_date, oi.order_item_id;

-- Q3. Total tickets sold for each event, including events with no sales.
SELECT e.event_id, e.event_name,
       SUM(CASE WHEN o.status = 'completed' AND p.payment_status = 'paid'
                THEN oi.quantity ELSE 0 END) AS tickets_sold
FROM events e
LEFT JOIN ticket_types t ON e.event_id = t.event_id
LEFT JOIN order_items oi ON t.ticket_type_id = oi.ticket_type_id
LEFT JOIN orders o ON oi.order_id = o.order_id
LEFT JOIN payments p ON o.order_id = p.order_id
GROUP BY e.event_id, e.event_name
ORDER BY tickets_sold DESC, e.event_id;

-- Q4. Remaining ticket inventory for a particular event (event 101).
SELECT e.event_id, e.event_name,
       COALESCE(SUM(t.total_quantity), 0) AS total_tickets,
       COALESCE(SUM(t.available_quantity), 0) AS remaining_tickets
FROM events e
LEFT JOIN ticket_types t ON e.event_id = t.event_id
WHERE e.event_id = 101
GROUP BY e.event_id, e.event_name;

-- Q5. Total paid ticket revenue for each event.
-- Use each order item's price, not the current ticket price or entire order payment.
SELECT e.event_id, e.event_name,
       SUM(CASE WHEN o.status = 'completed' AND p.payment_status = 'paid'
                THEN oi.quantity * oi.unit_price ELSE 0 END) AS total_revenue
FROM events e
LEFT JOIN ticket_types t ON e.event_id = t.event_id
LEFT JOIN order_items oi ON t.ticket_type_id = oi.ticket_type_id
LEFT JOIN orders o ON oi.order_id = o.order_id
LEFT JOIN payments p ON o.order_id = p.order_id
GROUP BY e.event_id, e.event_name
ORDER BY total_revenue DESC, e.event_id;

-- Q6. Customers who purchased the most tickets.
SELECT u.user_id, u.full_name, SUM(oi.quantity) AS tickets_purchased
FROM users u
JOIN orders o ON u.user_id = o.user_id
JOIN order_items oi ON o.order_id = oi.order_id
JOIN payments p ON o.order_id = p.order_id
WHERE o.status = 'completed' AND p.payment_status = 'paid'
GROUP BY u.user_id, u.full_name
ORDER BY tickets_purchased DESC, u.user_id;

-- Q7. Events exceeding a sales threshold (more than 3 tickets sold).
SELECT e.event_id, e.event_name, SUM(oi.quantity) AS tickets_sold
FROM events e
JOIN ticket_types t ON e.event_id = t.event_id
JOIN order_items oi ON t.ticket_type_id = oi.ticket_type_id
JOIN orders o ON oi.order_id = o.order_id
JOIN payments p ON o.order_id = p.order_id
WHERE o.status = 'completed' AND p.payment_status = 'paid'
GROUP BY e.event_id, e.event_name
HAVING SUM(oi.quantity) > 3
ORDER BY tickets_sold DESC, e.event_id;

-- Q8. Monthly ticket revenue, grouped by payment date.
SELECT DATE_TRUNC('month', p.payment_date)::date AS revenue_month,
       SUM(p.amount) AS monthly_revenue
FROM payments p
JOIN orders o ON p.order_id = o.order_id
WHERE o.status = 'completed' AND p.payment_status = 'paid'
GROUP BY DATE_TRUNC('month', p.payment_date)
ORDER BY revenue_month;
