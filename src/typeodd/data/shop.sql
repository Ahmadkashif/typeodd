-- A made-up shop, for the demo.
CREATE TABLE customer (
  id            BIGINT PRIMARY KEY,
  full_name     VARCHAR(120) NOT NULL,
  email         VARCHAR(200),
  phone         BIGINT,
  zip_code      INTEGER,
  signup_date   VARCHAR(20),
  is_active     BOOLEAN DEFAULT TRUE
);
CREATE TABLE product (
  id            BIGINT PRIMARY KEY,
  title         VARCHAR(200),
  unit_price    FLOAT NOT NULL,
  weight_kg     FLOAT,
  stock_count   INTEGER
);
CREATE TABLE sales_order (
  id            BIGINT PRIMARY KEY,
  customer_id   BIGINT REFERENCES customer (id),
  placed_at     TIMESTAMP,
  shipping_fee  DOUBLE PRECISION,
  total_price   DECIMAL(10, 2),
  delivery_date TEXT,
  comment       INTEGER
);
