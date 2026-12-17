import os
import sys
from datetime import date, datetime

import pandas as pd
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(BASE_DIR, "backend")
sys.path.insert(0, BACKEND_DIR)

from database import get_connection, init_db
from ml_engine import analyze_inventory

st.set_page_config(page_title="StokAman", page_icon="📦", layout="wide")
init_db()

st.title("📦 StokAman")
st.caption("Sistem pemantauan stok berisiko dengan prediksi penjualan dan rekomendasi berbasis Machine Learning.")

# Sidebar navigation
menu = st.sidebar.radio("Navigasi", ["Dashboard AI", "Data Barang", "Catat Penjualan", "Riwayat Penjualan"])


def rupiah(value):
    return "Rp" + f"{int(value):,}".replace(",", ".")


def load_products():
    conn = get_connection()
    try:
        return [dict(row) for row in conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()]
    finally:
        conn.close()


def refresh():
    st.rerun()


if menu == "Dashboard AI":
    st.subheader("Dashboard Risiko Persediaan")
    conn = get_connection()
    try:
        result = analyze_inventory(conn)
    finally:
        conn.close()

    summary = result["summary"]
    ml = result["ml_info"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Produk", summary["total_produk"])
    c2.metric("Risiko Tinggi", summary["risiko_tinggi"])
    c3.metric("Risiko Sedang", summary["risiko_sedang"])
    c4.metric("Risiko Rendah", summary["risiko_rendah"])

    st.markdown("### Hasil Analisis Produk")
    products = result["products"]
    if not products:
        st.info("Belum ada data produk. Tambahkan produk melalui menu Data Barang.")
    else:
        for p in products:
            risk = p["tingkat_risiko"]
            icon = {"Tinggi": "🔴", "Sedang": "🟠", "Rendah": "🟢"}.get(risk, "⚪")
            with st.expander(f"{icon} {p['nama']} — Risiko {risk}", expanded=(risk == "Tinggi")):
                a, b, c, d = st.columns(4)
                a.metric("Stok Saat Ini", f"{p['stok']} unit")
                b.metric("Sisa Kedaluwarsa", f"{p['sisa_hari']} hari")
                c.metric("Prediksi Terjual", f"{p['prediksi_penjualan']} unit")
                d.metric("Estimasi Sisa Stok", f"{p['estimasi_stok_tersisa']} unit")
                rec = p.get("rekomendasi") or {}
                st.markdown(f"**{rec.get('judul_rekomendasi', 'Rekomendasi')}**")
                if rec.get("ringkasan"):
                    st.write(rec["ringkasan"])
                if rec.get("persentase_diskon") is not None:
                    st.write(f"Harga setelah diskon: **{rupiah(rec.get('harga_setelah_diskon', 0))}** ({rec['persentase_diskon']}% diskon)")
                alternatives = rec.get("alternatif_tindakan", [])
                if alternatives:
                    st.markdown("**Tindakan yang disarankan:**")
                    for item in alternatives:
                        st.write(f"- {item}")
                st.caption(f"Sumber data: {p['sumber_data_label']} | Rata-rata penjualan harian: {p['rata_penjualan_harian']} unit")

    st.divider()
    st.markdown("### Informasi Machine Learning")
    st.write(f"**Algoritma:** {ml['algoritma']}")
    st.write(f"**Status model:** {'Terlatih' if ml['model_terlatih'] else 'Belum cukup data untuk pelatihan; menggunakan baseline kategori'}")
    x1, x2, x3 = st.columns(3)
    x1.metric("Sampel Latih", ml["jumlah_sampel_latih"])
    x2.metric("Catatan Penjualan Aktual", ml["jumlah_catatan_aktual"])
    x3.metric("Catatan Simulasi", ml["jumlah_catatan_simulasi"])
    st.caption(ml["catatan_transparansi"])

elif menu == "Data Barang":
    st.subheader("Data Barang")
    with st.expander("➕ Tambah Barang", expanded=False):
        with st.form("add_product", clear_on_submit=True):
            nama = st.text_input("Nama barang")
            kategori = st.text_input("Kategori")
            col1, col2, col3 = st.columns(3)
            stok = col1.number_input("Jumlah stok", min_value=0, step=1)
            harga_jual = col2.number_input("Harga jual (Rp)", min_value=0, step=1000)
            harga_modal = col3.number_input("Harga modal (Rp)", min_value=0, step=1000)
            expiry = st.date_input("Tanggal kedaluwarsa", value=date.today())
            submitted = st.form_submit_button("Simpan Barang", type="primary")
            if submitted:
                if not nama.strip() or not kategori.strip():
                    st.error("Nama barang dan kategori wajib diisi.")
                else:
                    now = datetime.now().isoformat(timespec="seconds")
                    conn = get_connection()
                    try:
                        conn.execute("""INSERT INTO products (nama, kategori, stok, harga_jual, harga_modal, tanggal_kedaluwarsa, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                                     (nama.strip(), kategori.strip(), int(stok), int(harga_jual), int(harga_modal), expiry.isoformat(), now, now))
                        conn.commit()
                        st.success("Barang berhasil ditambahkan.")
                        refresh()
                    finally:
                        conn.close()

    products = load_products()
    if products:
        df = pd.DataFrame(products)[["id", "nama", "kategori", "stok", "harga_jual", "harga_modal", "tanggal_kedaluwarsa"]]
        df.columns = ["ID", "Nama Barang", "Kategori", "Stok", "Harga Jual", "Harga Modal", "Kedaluwarsa"]
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.markdown("#### Hapus Barang")
        options = {f"{p['nama']} (ID: {p['id']})": p["id"] for p in products}
        selected = st.selectbox("Pilih barang yang ingin dihapus", list(options.keys()))
        if st.button("Hapus Barang", type="secondary"):
            conn = get_connection()
            try:
                conn.execute("DELETE FROM products WHERE id = ?", (options[selected],))
                conn.commit()
                st.success("Barang berhasil dihapus.")
                refresh()
            finally:
                conn.close()
    else:
        st.info("Belum ada barang. Tambahkan barang terlebih dahulu.")

elif menu == "Catat Penjualan":
    st.subheader("Catat Penjualan")
    products = load_products()
    if not products:
        st.info("Tambahkan barang terlebih dahulu melalui menu Data Barang.")
    else:
        options = {f"{p['nama']} (stok: {p['stok']})": p for p in products}
        with st.form("record_sale"):
            selected = st.selectbox("Pilih barang", list(options.keys()))
            qty = st.number_input("Jumlah terjual", min_value=1, step=1)
            sale_date = st.date_input("Tanggal penjualan", value=date.today())
            submitted = st.form_submit_button("Simpan Penjualan", type="primary")
            if submitted:
                product = options[selected]
                if qty > product["stok"]:
                    st.error(f"Stok tidak cukup. Stok tersedia: {product['stok']} unit.")
                else:
                    now = datetime.now().isoformat(timespec="seconds")
                    conn = get_connection()
                    try:
                        conn.execute("INSERT INTO sales (product_id, tanggal, jumlah, is_simulated, created_at) VALUES (?, ?, ?, 0, ?)",
                                     (product["id"], sale_date.isoformat(), int(qty), now))
                        conn.execute("UPDATE products SET stok = stok - ?, updated_at = ? WHERE id = ?",
                                     (int(qty), now, product["id"]))
                        conn.commit()
                        st.success("Penjualan berhasil dicatat dan stok telah diperbarui.")
                        refresh()
                    finally:
                        conn.close()

elif menu == "Riwayat Penjualan":
    st.subheader("Riwayat Penjualan")
    conn = get_connection()
    try:
        rows = conn.execute("""SELECT s.id, p.nama AS nama_produk, p.kategori, s.tanggal, s.jumlah,
                              CASE WHEN s.is_simulated = 1 THEN 'Simulasi' ELSE 'Aktual' END AS sumber
                              FROM sales s JOIN products p ON p.id = s.product_id
                              ORDER BY s.tanggal DESC, s.id DESC LIMIT 500""").fetchall()
        data = [dict(row) for row in rows]
    finally:
        conn.close()
    if data:
        df = pd.DataFrame(data)
        df.columns = ["ID", "Nama Barang", "Kategori", "Tanggal", "Jumlah Terjual", "Jenis Data"]
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("Belum ada riwayat penjualan.")

st.sidebar.divider()
st.sidebar.caption("StokAman · Inventory Risk Monitoring")
