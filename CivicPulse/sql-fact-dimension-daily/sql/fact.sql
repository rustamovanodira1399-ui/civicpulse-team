-- Table: fact
-- Grain: One row represents one sales transaction.

CREATE TABLE IF NOT EXISTS fact (
    transaction_id INTEGER PRIMARY KEY,
    category_id INTEGER,
    amount DECIMAL(10,2),
    transaction_date DATE
);

INSERT INTO fact VALUES
    (101, 1, 1500.00, '2026-12-19'),
    (102, 2, 800.00, '2026-12-19'),
    (103, 3, 500.00, '2026-12-20'),
    (104, 1, 2000.00, '2026-12-20')
ON CONFLICT (transaction_id) DO NOTHING;