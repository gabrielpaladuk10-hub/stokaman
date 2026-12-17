from __future__ import annotations

import os
from datetime import date, datetime

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from database import get_connection, init_db
from ml_engine import analyze_inventory

FRONTEND_DIST = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
)

app = Flask(__name__, static_folder=FRONTEND_DIST, static_url_path="")
CORS(app)

init_db()


def _validate_product_payload(data: dict) -> tuple[dict | None, str | None]:
    required_fields = [
        "nama",
        "kategori",
        "stok",
        "harga_jual",
        "harga_modal",
        "tanggal_kedaluwarsa",
    ]
    for field in required_fields:
        if field not in data or data[field] is None or str(data[field]).strip() == "":
            return None, f"Kolom '{field}' wajib diisi."

    nama = str(data["nama"]).strip()
    kategori = str(data["kategori"]).strip()

    try:
        stok = int(data["stok"])
        harga_jual = int(data["harga_jual"])
        harga_modal = int(data["harga_modal"])
    except (ValueError, TypeError):
        return None, "Stok, harga jual, dan harga modal harus berupa angka bulat."

    if stok < 0:
        return None, "Jumlah stok tidak boleh negatif."
    if harga_jual < 0 or harga_modal < 0:
        return None, "Harga jual dan harga modal tidak boleh negatif."

    tanggal_str = str(data["tanggal_kedaluwarsa"]).strip()
    try:
        date.fromisoformat(tanggal_str)
    except ValueError:
        return None, "Format tanggal kedaluwarsa tidak valid (gunakan YYYY-MM-DD)."

    return {
        "nama": nama,
        "kategori": kategori,
        "stok": stok,
        "harga_jual": harga_jual,
        "harga_modal": harga_modal,
        "tanggal_kedaluwarsa": tanggal_str,
    }, None


@app.get("/api/health")
def health_check():
    return jsonify({"status": "ok", "app": "StokAman"})


@app.get("/api/dashboard")
def get_dashboard():
    conn = get_connection()
    try:
        result = analyze_inventory(conn)
        return jsonify(result)
    finally:
        conn.close()


@app.post("/api/products")
def create_product():
    payload = request.get_json(silent=True) or {}
    clean, err = _validate_product_payload(payload)
    if err:
        return jsonify({"error": err}), 400

    now_iso = datetime.now().isoformat(timespec="seconds")
    conn = get_connection()
    try:
        cur = conn.execute(
            """
            INSERT INTO products (
                nama, kategori, stok, harga_jual, harga_modal,
                tanggal_kedaluwarsa, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                clean["nama"],
                clean["kategori"],
                clean["stok"],
                clean["harga_jual"],
                clean["harga_modal"],
                clean["tanggal_kedaluwarsa"],
                now_iso,
                now_iso,
            ),
        )
        conn.commit()
        product_id = cur.lastrowid
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        return jsonify({"message": "Produk berhasil ditambahkan.", "product": dict(row)}), 201
    finally:
        conn.close()


@app.put("/api/products/<int:product_id>")
def update_product(product_id: int):
    payload = request.get_json(silent=True) or {}
    clean, err = _validate_product_payload(payload)
    if err:
        return jsonify({"error": err}), 400

    now_iso = datetime.now().isoformat(timespec="seconds")
    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT id FROM products WHERE id = ?", (product_id,)
        ).fetchone()
        if not existing:
            return jsonify({"error": "Produk tidak ditemukan."}), 404

        conn.execute(
            """
            UPDATE products
            SET nama = ?, kategori = ?, stok = ?, harga_jual = ?,
                harga_modal = ?, tanggal_kedaluwarsa = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                clean["nama"],
                clean["kategori"],
                clean["stok"],
                clean["harga_jual"],
                clean["harga_modal"],
                clean["tanggal_kedaluwarsa"],
                now_iso,
                product_id,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        return jsonify({"message": "Produk berhasil diperbarui.", "product": dict(row)})
    finally:
        conn.close()


@app.delete("/api/products/<int:product_id>")
def delete_product(product_id: int):
    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT id, nama FROM products WHERE id = ?", (product_id,)
        ).fetchone()
        if not existing:
            return jsonify({"error": "Produk tidak ditemukan."}), 404

        conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()
        return jsonify({"message": f"Produk '{existing['nama']}' berhasil dihapus."})
    finally:
        conn.close()


@app.get("/api/sales")
def list_sales():
    product_id = request.args.get("product_id", type=int)
    limit = request.args.get("limit", default=200, type=int)
    limit = max(1, min(limit, 1000))

    conn = get_connection()
    try:
        if product_id is not None:
            rows = conn.execute(
                """
                SELECT s.id, s.product_id, p.nama AS nama_produk, p.kategori,
                       s.tanggal, s.jumlah, s.is_simulated, s.created_at
                FROM sales s
                JOIN products p ON p.id = s.product_id
                WHERE s.product_id = ?
                ORDER BY s.tanggal DESC, s.id DESC
                LIMIT ?
                """,
                (product_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT s.id, s.product_id, p.nama AS nama_produk, p.kategori,
                       s.tanggal, s.jumlah, s.is_simulated, s.created_at
                FROM sales s
                JOIN products p ON p.id = s.product_id
                ORDER BY s.tanggal DESC, s.id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return jsonify({"sales": [dict(r) for r in rows]})
    finally:
        conn.close()


@app.post("/api/sales")
def record_sale():
    payload = request.get_json(silent=True) or {}

    try:
        product_id = int(payload.get("product_id"))
        jumlah = int(payload.get("jumlah"))
    except (TypeError, ValueError):
        return jsonify({"error": "Produk dan jumlah terjual harus diisi dengan benar."}), 400

    if jumlah <= 0:
        return jsonify({"error": "Jumlah produk terjual harus lebih dari 0."}), 400

    tanggal_str = str(payload.get("tanggal") or date.today().isoformat()).strip()
    try:
        date.fromisoformat(tanggal_str)
    except ValueError:
        return jsonify({"error": "Format tanggal penjualan tidak valid (gunakan YYYY-MM-DD)."}), 400

    now_iso = datetime.now().isoformat(timespec="seconds")
    conn = get_connection()
    try:
        product = conn.execute(
            "SELECT id, nama, stok FROM products WHERE id = ?", (product_id,)
        ).fetchone()
        if not product:
            return jsonify({"error": "Produk tidak ditemukan."}), 404

        if int(product["stok"]) < jumlah:
            return (
                jsonify(
                    {
                        "error": (
                            f"Stok '{product['nama']}' tidak mencukupi "
                            f"(tersedia {product['stok']} unit, dicatat {jumlah} unit)."
                        )
                    }
                ),
                400,
            )

        conn.execute(
            """
            INSERT INTO sales (product_id, tanggal, jumlah, is_simulated, created_at)
            VALUES (?, ?, ?, 0, ?)
            """,
            (product_id, tanggal_str, jumlah, now_iso),
        )
        conn.execute(
            """
            UPDATE products
            SET stok = stok - ?, updated_at = ?
            WHERE id = ?
            """,
            (jumlah, now_iso, product_id),
        )
        conn.commit()
        return (
            jsonify(
                {
                    "message": f"Penjualan {jumlah} unit '{product['nama']}' berhasil dicatat.",
                    "stok_baru": int(product["stok"]) - jumlah,
                }
            ),
            201,
        )
    finally:
        conn.close()


@app.get("/")
def serve_index():
    if os.path.exists(os.path.join(FRONTEND_DIST, "index.html")):
        return send_from_directory(FRONTEND_DIST, "index.html")
    return jsonify(
        {
            "app": "StokAman API",
            "message": "Backend Flask berjalan. Jalankan frontend React atau build frontend ke frontend/dist.",
        }
    )


@app.errorhandler(404)
def handle_not_found(e):
    if not request.path.startswith("/api/") and os.path.exists(
        os.path.join(FRONTEND_DIST, "index.html")
    ):
        return send_from_directory(FRONTEND_DIST, "index.html")
    return jsonify({"error": "Endpoint tidak ditemukan."}), 404


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    host = "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1"
    app.run(host=host, port=port, debug=False)
