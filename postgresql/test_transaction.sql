-- Run once after loading schema, sample data, and purchase function.
-- Compare actual output before, after rollback, and after commit.
SELECT 'BEFORE' AS stage, available_quantity,
       (SELECT COUNT(*) FROM orders) AS order_count,
       (SELECT COUNT(*) FROM order_items) AS item_count,
       (SELECT COUNT(*) FROM payments) AS payment_count
FROM ticket_types WHERE ticket_type_id = 1;

-- Demonstrate all four writes being undone.
BEGIN;
SELECT purchase_tickets(1, 1, 2) AS temporary_order_id;
SELECT 'INSIDE TRANSACTION' AS stage, available_quantity,
       (SELECT COUNT(*) FROM orders) AS order_count,
       (SELECT COUNT(*) FROM order_items) AS item_count,
       (SELECT COUNT(*) FROM payments) AS payment_count
FROM ticket_types WHERE ticket_type_id = 1;
ROLLBACK;

SELECT 'AFTER ROLLBACK' AS stage, available_quantity,
       (SELECT COUNT(*) FROM orders) AS order_count,
       (SELECT COUNT(*) FROM order_items) AS item_count,
       (SELECT COUNT(*) FROM payments) AS payment_count
FROM ticket_types WHERE ticket_type_id = 1;

-- Demonstrate an invalid purchase being rejected. The exception handler rolls back
-- the failed statement's subtransaction; no inventory or order changes persist.
DO $$
BEGIN
    PERFORM purchase_tickets(1, 1, 999999);
    RAISE EXCEPTION 'Expected insufficient inventory error but purchase succeeded';
EXCEPTION WHEN raise_exception THEN
    IF SQLERRM = 'Not enough tickets available' THEN
        RAISE NOTICE 'PASS: insufficient inventory rejected';
    ELSE
        RAISE;
    END IF;
END;
$$;

-- Demonstrate a completed purchase (this changes the sample data).
BEGIN;
SELECT purchase_tickets(1, 1, 2) AS new_order_id;
COMMIT;

SELECT 'AFTER COMMIT' AS stage, available_quantity,
       (SELECT COUNT(*) FROM orders) AS order_count,
       (SELECT COUNT(*) FROM order_items) AS item_count,
       (SELECT COUNT(*) FROM payments) AS payment_count
FROM ticket_types WHERE ticket_type_id = 1;
