-- Reusable ticket purchase function. One ticket type per purchase in this prototype.
-- The calling transaction commits or rolls back all four database changes together.
CREATE OR REPLACE FUNCTION purchase_tickets(
    p_user_id INT, p_ticket_type_id INT, p_quantity INT
) RETURNS INT
LANGUAGE plpgsql
AS $$
DECLARE
    v_price DECIMAL(10,2);
    v_available INT;
    v_order_id INT;
BEGIN
    IF p_quantity IS NULL OR p_quantity <= 0 THEN
        RAISE EXCEPTION 'Ticket quantity must be positive';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM users WHERE user_id = p_user_id) THEN
        RAISE EXCEPTION 'User not found';
    END IF;

    -- Lock the ticket inventory so simultaneous purchases cannot oversell it.
    SELECT price, available_quantity INTO v_price, v_available
    FROM ticket_types
    WHERE ticket_type_id = p_ticket_type_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Ticket type not found';
    END IF;
    IF v_available < p_quantity THEN
        RAISE EXCEPTION 'Not enough tickets available';
    END IF;

    INSERT INTO orders (user_id, status)
    VALUES (p_user_id, 'completed')
    RETURNING order_id INTO v_order_id;

    INSERT INTO order_items (order_id, ticket_type_id, quantity, unit_price)
    VALUES (v_order_id, p_ticket_type_id, p_quantity, v_price);

    UPDATE ticket_types
    SET available_quantity = available_quantity - p_quantity
    WHERE ticket_type_id = p_ticket_type_id;

    INSERT INTO payments (order_id, amount, payment_method, payment_status)
    VALUES (v_order_id, v_price * p_quantity, 'simulated', 'paid');

    RETURN v_order_id;
END;
$$;

-- Run these statements separately in psql to demonstrate a successful purchase:
-- BEGIN;
-- SELECT purchase_tickets(1, 1, 2) AS new_order_id;
-- COMMIT;
-- If a purchase fails, the caller must issue ROLLBACK instead of COMMIT.
-- FastAPI must invalidate the affected event cache AFTER a successful commit.
