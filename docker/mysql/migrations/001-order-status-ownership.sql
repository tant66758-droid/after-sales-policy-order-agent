-- One-time upgrade for a database initialized with the earlier demo schema.
-- Do not run this on a fresh volume, which already receives the current init scripts.
-- Review the owner mapping before use if sales_orders contains non-demo records.

USE enterprise_operations;

ALTER TABLE sales_orders
    ADD COLUMN tenant_id VARCHAR(128) NULL AFTER sales_order_id,
    ADD COLUMN owner_subject_id VARCHAR(128) NULL AFTER tenant_id,
    ADD INDEX idx_sales_orders_owner_order (tenant_id, owner_subject_id, order_number);

CREATE TABLE sales_order_status_history (
    sales_order_status_history_id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    sales_order_id VARCHAR(20) NOT NULL,
    status_type VARCHAR(20) NOT NULL,
    status VARCHAR(30) NOT NULL,
    changed_at DATETIME(6) NOT NULL,
    CONSTRAINT fk_sales_order_status_history_order FOREIGN KEY (sales_order_id)
        REFERENCES sales_orders(sales_order_id),
    CONSTRAINT chk_sales_order_status_history_type CHECK (status_type IN ('fulfillment', 'refund')),
    CONSTRAINT chk_sales_order_status_history_value CHECK (
        (status_type = 'fulfillment' AND status IN ('confirmed', 'processing', 'shipped', 'delivered', 'cancelled'))
        OR (status_type = 'refund' AND status IN ('none', 'requested', 'reviewing', 'approved', 'rejected', 'refunded'))
    ),
    INDEX idx_sales_order_status_current (sales_order_id, status_type, changed_at, sales_order_status_history_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

UPDATE sales_orders
SET tenant_id = 'local-demo-tenant', owner_subject_id = 'local-demo-principal'
WHERE order_number IN ('SO-2026-0401', 'SO-2026-0503', 'SO-2026-0602');

UPDATE sales_orders
SET tenant_id = 'tenant-a', owner_subject_id = 'customer-alice'
WHERE order_number IN ('SO-2026-0402', 'SO-2026-0501', 'SO-2026-0504', 'SO-2026-0603');

UPDATE sales_orders
SET tenant_id = 'tenant-b', owner_subject_id = 'customer-bob'
WHERE order_number IN ('SO-2026-0502', 'SO-2026-0601', 'SO-2026-0604');

INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'fulfillment', 'confirmed', '2026-04-05 09:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0401';
INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'fulfillment', 'shipped', '2026-04-07 14:30:00'
FROM sales_orders WHERE order_number = 'SO-2026-0401';
INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'refund', 'none', '2026-04-05 09:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0401';

INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'fulfillment', 'confirmed', '2026-04-22 10:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0402';
INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'fulfillment', 'shipped', '2026-04-24 16:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0402';
INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'refund', 'requested', '2026-05-02 11:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0402';
INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'refund', 'reviewing', '2026-05-03 08:30:00'
FROM sales_orders WHERE order_number = 'SO-2026-0402';

INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'fulfillment', 'delivered', '2026-05-08 13:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0501';
INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'refund', 'refunded', '2026-05-10 17:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0501';

INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'fulfillment', 'processing', '2026-05-10 09:15:00'
FROM sales_orders WHERE order_number = 'SO-2026-0502';
INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'refund', 'none', '2026-05-10 09:15:00'
FROM sales_orders WHERE order_number = 'SO-2026-0502';

INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'fulfillment', 'cancelled', '2026-05-20 12:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0503';
INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'refund', 'none', '2026-05-20 12:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0503';

INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'fulfillment', 'shipped', '2026-05-26 15:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0504';
INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'refund', 'requested', '2026-05-29 10:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0504';

INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'fulfillment', 'delivered', '2026-06-06 14:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0601';
INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'refund', 'rejected', '2026-06-12 16:30:00'
FROM sales_orders WHERE order_number = 'SO-2026-0601';

INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'fulfillment', 'confirmed', '2026-06-10 11:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0602';
INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'refund', 'none', '2026-06-10 11:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0602';

INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'fulfillment', 'shipped', '2026-06-20 10:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0603';
INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'refund', 'none', '2026-06-18 08:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0603';

INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'fulfillment', 'cancelled', '2026-06-24 17:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0604';
INSERT INTO sales_order_status_history (sales_order_id, status_type, status, changed_at)
SELECT sales_order_id, 'refund', 'none', '2026-06-24 17:00:00'
FROM sales_orders WHERE order_number = 'SO-2026-0604';
