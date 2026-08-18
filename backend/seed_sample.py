"""Seed sample e-commerce data into the sample_db PostgreSQL database."""

import asyncio
from datetime import datetime

import asyncpg

DDL = """
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL,
    age INT,
    city VARCHAR(50),
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    price NUMERIC(10, 2) NOT NULL,
    stock INT NOT NULL DEFAULT 0
);

CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES users(id),
    product_id INT NOT NULL REFERENCES products(id),
    quantity INT NOT NULL,
    total_amount NUMERIC(10, 2) NOT NULL,
    status VARCHAR(20) NOT NULL,
    order_date TIMESTAMP NOT NULL DEFAULT NOW()
);
"""

USERS = [
    ("zhang_san", "zhangsan@example.com", 28, "Beijing"),
    ("li_si", "lisi@example.com", 34, "Shanghai"),
    ("wang_wu", "wangwu@example.com", 23, "Guangzhou"),
    ("zhao_liu", "zhaoliu@example.com", 45, "Shenzhen"),
    ("sun_qi", "sunqi@example.com", 31, "Hangzhou"),
    ("zhou_ba", "zhouba@example.com", 27, "Chengdu"),
    ("wu_jiu", "wujiu@example.com", 38, "Beijing"),
    ("zheng_shi", "zhengshi@example.com", 29, "Shanghai"),
    ("qian_bai", "qianbai@example.com", None, "Wuhan"),
    ("liu_qian", "liuqian@example.com", 52, "Nanjing"),
]

PRODUCTS = [
    ("MacBook Pro 14\"", "Electronics", 14999.00, 25),
    ("iPhone 15", "Electronics", 5999.00, 120),
    ("AirPods Pro", "Electronics", 1899.00, 300),
    ("Mechanical Keyboard K870", "Electronics", 399.00, 0),
    ("Ergonomic Office Chair", "Furniture", 1299.00, 45),
    ("Standing Desk 120cm", "Furniture", 1599.00, 30),
    ("Desk Lamp LED", "Furniture", 199.00, 200),
    ("Python Programming Guide", "Books", 89.00, 150),
    ("Database Internals", "Books", 129.00, 80),
    ("Green Tea 500g", "Food", 68.00, 500),
    ("Coffee Beans 1kg", "Food", 158.00, 220),
    ("Yoga Mat", "Sports", 149.00, 90),
]

ORDERS = [
    (1, 2, 1, 5999.00, "completed", "2024-01-15 10:30:00"),
    (2, 1, 1, 14999.00, "completed", "2024-02-03 14:20:00"),
    (2, 3, 2, 3798.00, "completed", "2024-02-03 14:25:00"),
    (3, 8, 1, 89.00, "pending", "2024-03-10 09:15:00"),
    (4, 5, 1, 1299.00, "completed", "2024-03-22 16:45:00"),
    (5, 12, 1, 149.00, "cancelled", "2024-04-01 11:00:00"),
    (6, 2, 3, 17997.00, "completed", "2024-04-18 20:30:00"),
    (7, 11, 5, 790.00, "completed", "2024-05-05 08:50:00"),
    (8, 6, 1, 1599.00, "pending", "2024-05-20 13:10:00"),
    (9, 10, 4, 272.00, "completed", "2024-06-01 19:25:00"),
    (10, 7, 2, 398.00, "completed", "2024-06-15 10:05:00"),
    (1, 9, 1, 129.00, "completed", "2024-07-02 15:40:00"),
    (3, 2, 2, 11998.00, "completed", "2024-07-19 09:30:00"),
    (5, 3, 3, 5697.00, "cancelled", "2024-08-04 17:55:00"),
    (7, 8, 6, 534.00, "completed", "2024-08-21 12:00:00"),
]


async def main() -> None:
    conn = await asyncpg.connect(
        "postgresql://postgres:postgres@127.0.0.1:5432/sample_db"
    )
    try:
        await conn.execute(DDL)
        await conn.executemany(
            "INSERT INTO users (username, email, age, city) VALUES ($1, $2, $3, $4)",
            USERS,
        )
        await conn.executemany(
            "INSERT INTO products (name, category, price, stock) VALUES ($1, $2, $3, $4)",
            PRODUCTS,
        )
        await conn.executemany(
            "INSERT INTO orders (user_id, product_id, quantity, total_amount, status, order_date) "
            "VALUES ($1, $2, $3, $4, $5, $6)",
            [
                (uid, pid, qty, amount, status, datetime.fromisoformat(dt))
                for uid, pid, qty, amount, status, dt in ORDERS
            ],
        )
        counts = {
            t: await conn.fetchval(f"SELECT COUNT(*) FROM {t}")
            for t in ("users", "products", "orders")
        }
        print(f"Seeded: {counts}")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
