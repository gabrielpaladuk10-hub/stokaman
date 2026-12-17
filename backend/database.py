import os
import random
import sqlite3
from datetime import date, datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stokaman.db")


def get_connection() -> sqlite3.Connection:
    """Create a SQLite connection with foreign keys and Row factory enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    """Initialize SQLite schema and seed demo data once if database is fresh."""
    conn = get_connection()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS app_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL,
                kategori TEXT NOT NULL,
                stok INTEGER NOT NULL CHECK(stok >= 0),
                harga_jual INTEGER NOT NULL CHECK(harga_jual >= 0),
                harga_modal INTEGER NOT NULL CHECK(harga_modal >= 0),
                tanggal_kedaluwarsa TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                tanggal TEXT NOT NULL,
                jumlah INTEGER NOT NULL CHECK(jumlah > 0),
                is_simulated INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_sales_product_date
                ON sales(product_id, tanggal);
            """
        )
        conn.commit()
        seed_demo_data_if_needed(conn)
    finally:
        conn.close()


def seed_demo_data_if_needed(conn: sqlite3.Connection) -> None:
    """Populate realistic multi-month UMKM simulation data on first launch."""
    row = conn.execute(
        "SELECT value FROM app_meta WHERE key = 'demo_seeded'"
    ).fetchone()
    if row is not None:
        return

    existing_count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if existing_count > 0:
        conn.execute(
            "INSERT OR REPLACE INTO app_meta (key, value) VALUES ('demo_seeded', '1')"
        )
        conn.commit()
        return

    today = date.today()
    now_iso = datetime.now().isoformat(timespec="seconds")
    rng = random.Random(42)

    demo_products = [
        {
            "nama": "Roti Cokelat",
            "kategori": "Roti & Kue",
            "stok": 50,
            "harga_jual": 10000,
            "harga_modal": 6000,
            "days_to_expiry": 10,
            "base_daily": 2.8,
            "weekend_mult": 1.35,
        },
        {
            "nama": "Susu Segar UHT 1L",
            "kategori": "Minuman",
            "stok": 42,
            "harga_jual": 22000,
            "harga_modal": 16500,
            "days_to_expiry": 6,
            "base_daily": 2.4,
            "weekend_mult": 1.25,
        },
        {
            "nama": "Yogurt Mangga 250ml",
            "kategori": "Produk Segar",
            "stok": 28,
            "harga_jual": 14000,
            "harga_modal": 13200,
            "days_to_expiry": 5,
            "base_daily": 1.8,
            "weekend_mult": 1.2,
        },
        {
            "nama": "Kue Nastar Toples",
            "kategori": "Roti & Kue",
            "stok": 26,
            "harga_jual": 45000,
            "harga_modal": 28000,
            "days_to_expiry": 14,
            "base_daily": 1.4,
            "weekend_mult": 1.4,
        },
        {
            "nama": "Sambal Roa Kemasan",
            "kategori": "Bumbu & Sambal",
            "stok": 34,
            "harga_jual": 32000,
            "harga_modal": 19000,
            "days_to_expiry": 22,
            "base_daily": 1.3,
            "weekend_mult": 1.15,
        },
        {
            "nama": "Keripik Tempe Renyah",
            "kategori": "Camilan",
            "stok": 30,
            "harga_jual": 15000,
            "harga_modal": 9000,
            "days_to_expiry": 20,
            "base_daily": 2.5,
            "weekend_mult": 1.3,
        },
        {
            "nama": "Minuman Jahe Merah",
            "kategori": "Minuman",
            "stok": 18,
            "harga_jual": 12000,
            "harga_modal": 7000,
            "days_to_expiry": 12,
            "base_daily": 2.1,
            "weekend_mult": 1.1,
        },
    ]

    for item in demo_products:
        expiry_str = (today + timedelta(days=item["days_to_expiry"])).isoformat()
        cur = conn.execute(
            """
            INSERT INTO products (
                nama, kategori, stok, harga_jual, harga_modal,
                tanggal_kedaluwarsa, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["nama"],
                item["kategori"],
                item["stok"],
                item["harga_jual"],
                item["harga_modal"],
                expiry_str,
                now_iso,
                now_iso,
            ),
        )
        product_id = cur.lastrowid

        # Generate 75 days of simulated multi-month sales history (ending yesterday)
        for offset in range(75, 0, -1):
            sale_day = today - timedelta(days=offset)
            is_weekend = sale_day.weekday() >= 5
            payday_boost = 1.15 if sale_day.day in (1, 2, 3, 25, 26, 27, 28) else 1.0
            expected = item["base_daily"] * (item["weekend_mult"] if is_weekend else 1.0) * payday_boost
            noise = rng.gauss(0, 0.7)
            qty = max(0, int(round(expected + noise)))
            if qty > 0:
                conn.execute(
                    """
                    INSERT INTO sales (product_id, tanggal, jumlah, is_simulated, created_at)
                    VALUES (?, ?, ?, 1, ?)
                    """,
                    (product_id, sale_day.isoformat(), qty, now_iso),
                )

    conn.execute(
        "INSERT OR REPLACE INTO app_meta (key, value) VALUES ('demo_seeded', '1')"
    )
    conn.commit()
