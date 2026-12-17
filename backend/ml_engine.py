from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta
from typing import Any

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score

CATEGORY_MAP = {
    "Roti & Kue": 0,
    "Minuman": 1,
    "Produk Segar": 2,
    "Makanan Olahan": 3,
    "Bumbu & Sambal": 4,
    "Camilan": 5,
    "Lainnya": 6,
}

CATEGORY_ELASTICITY = {
    "Roti & Kue": 2.1,
    "Minuman": 1.8,
    "Produk Segar": 2.3,
    "Makanan Olahan": 1.9,
    "Bumbu & Sambal": 1.4,
    "Camilan": 1.7,
    "Lainnya": 1.6,
}

FEATURE_NAMES = [
    "category_code",
    "harga_jual",
    "harga_modal",
    "margin_ratio",
    "day_of_week",
    "is_weekend",
    "day_of_month",
    "rolling_7d_avg",
    "rolling_14d_avg",
    "rolling_30d_avg",
    "trend_ratio",
]


def _fmt_rp(amount: int) -> str:
    return f"Rp{amount:,}".replace(",", ".")


def _encode_category(kategori: str) -> int:
    if kategori in CATEGORY_MAP:
        return CATEGORY_MAP[kategori]
    return CATEGORY_MAP["Lainnya"]


def _build_feature_row(
    product: dict[str, Any],
    target_day: date,
    history_buffer: list[float],
) -> list[float]:
    harga_jual = float(product["harga_jual"])
    harga_modal = float(product["harga_modal"])
    margin_ratio = (harga_jual - harga_modal) / max(1.0, harga_jual)

    r7 = float(np.mean(history_buffer[-7:])) if history_buffer else 0.0
    r14 = float(np.mean(history_buffer[-14:])) if history_buffer else 0.0
    r30 = float(np.mean(history_buffer[-30:])) if history_buffer else 0.0
    trend_ratio = (r7 + 0.1) / (r30 + 0.1)

    dow = target_day.weekday()
    return [
        float(_encode_category(product["kategori"])),
        harga_jual,
        harga_modal,
        margin_ratio,
        float(dow),
        1.0 if dow >= 5 else 0.0,
        float(target_day.day),
        r7,
        r14,
        r30,
        trend_ratio,
    ]


def _determine_risk(
    stok: int,
    sisa_hari: int,
    estimasi_tersisa: int,
) -> str:
    if stok <= 0:
        return "Rendah"
    if sisa_hari < 0:
        return "Tinggi"
    if estimasi_tersisa <= 0:
        return "Rendah"

    rasio_tersisa = estimasi_tersisa / stok
    if rasio_tersisa >= 0.30 or (sisa_hari <= 5 and rasio_tersisa >= 0.15):
        return "Tinggi"
    if rasio_tersisa >= 0.10 or (sisa_hari <= 10 and estimasi_tersisa >= 3):
        return "Sedang"
    return "Rendah"


def optimize_discount(
    product: dict[str, Any],
    sisa_hari: int,
    prediksi_penjualan: int,
    estimasi_tersisa: int,
    tingkat_risiko: str,
) -> dict[str, Any]:
    """
    Hitung rekomendasi diskon optimal berbasis hasil prediksi Random Forest.
    Menggunakan simulasi elastisitas permintaan dan batas keuntungan minimum
    agar harga jual tidak pernah turun di bawah harga modal.
    """
    stok = int(product["stok"])
    harga_jual = int(product["harga_jual"])
    harga_modal = int(product["harga_modal"])
    kategori = product["kategori"]

    # Batas keuntungan minimum per unit: minimal Rp300 atau 5% dari harga modal
    batas_keuntungan_min = max(300, int(round(0.05 * harga_modal)))
    margin_normal = harga_jual - harga_modal

    base_info = {
        "harga_normal": harga_jual,
        "harga_modal": harga_modal,
        "batas_keuntungan_minimum": batas_keuntungan_min,
        "persentase_diskon": 0,
        "nominal_diskon": 0,
        "harga_setelah_diskon": harga_jual,
        "estimasi_keuntungan_unit": margin_normal,
        "metode_label": "Simulasi Optimasi Profit & Risiko (Bukan Prediksi Langsung Diskon oleh ML)",
    }

    if stok <= 0:
        return {
            **base_info,
            "jenis_rekomendasi": "stok_habis",
            "judul_rekomendasi": "Stok Habis",
            "ringkasan": "Stok produk saat ini 0 unit. Tidak perlu strategi diskon; pertimbangkan restock bila permintaan masih tinggi.",
            "alternatif_tindakan": ["Catat restock bila ingin melanjutkan penjualan"],
            "opsi_dibandingkan": [],
        }

    if sisa_hari < 0:
        return {
            **base_info,
            "jenis_rekomendasi": "kedaluwarsa",
            "judul_rekomendasi": "Produk Melewati Tanggal Kedaluwarsa",
            "ringkasan": "Produk sudah melewati tanggal kedaluwarsa. Jangan dijual ke konsumen dan segera pisahkan dari etalase.",
            "alternatif_tindakan": [
                "Tarik produk dari rak penjualan",
                "Evaluasi jumlah pembelian batch berikutnya",
            ],
            "opsi_dibandingkan": [],
        }

    if estimasi_tersisa <= 0 or (tingkat_risiko == "Rendah" and estimasi_tersisa <= 1):
        return {
            **base_info,
            "jenis_rekomendasi": "pertahankan_harga",
            "judul_rekomendasi": "Pertahankan Harga Normal",
            "ringkasan": (
                f"Berdasarkan prediksi penjualan ({prediksi_penjualan} unit), stok saat ini ({stok} unit) "
                "berpotensi terjual habis sebelum kedaluwarsa tanpa perlu potongan harga."
            ),
            "alternatif_tindakan": [
                "Pertahankan harga jual normal untuk menjaga margin keuntungan",
                "Pastikan produk tetap tertata di area yang mudah terlihat",
            ],
            "opsi_dibandingkan": [],
        }

    # Cek apakah margin memungkinkan diskon dengan tetap memenuhi batas keuntungan minimum
    harga_min_aman = harga_modal + batas_keuntungan_min
    if harga_jual <= harga_modal or harga_jual <= harga_min_aman:
        return {
            **base_info,
            "jenis_rekomendasi": "non_diskon",
            "judul_rekomendasi": "Diskon Tidak Direkomendasikan (Margin Tipis)",
            "ringkasan": (
                f"Margin saat ini ({_fmt_rp(margin_normal)}/unit) terlalu dekat dengan batas keuntungan minimum "
                f"({_fmt_rp(batas_keuntungan_min)}/unit). Memberikan diskon berisiko menurunkan harga mendekati atau di bawah modal."
            ),
            "alternatif_tindakan": [
                "Bundling Produk: gabungkan dengan produk ber-margin tinggi sebagai paket hemat",
                "Promo Penjualan: tampilkan di posisi terdepan kasir atau beri bonus pembelian minimal",
                "Tawarkan paket khusus pelanggan tetap atau reseller lokal",
            ],
            "opsi_dibandingkan": [],
        }

    # Simulasi elastisitas permintaan terhadap diskon (dijelaskan transparan sebagai simulasi)
    base_elasticity = CATEGORY_ELASTICITY.get(kategori, 1.6)
    urgency_factor = 1.0 + min(0.5, max(0.0, (14 - sisa_hari) / 28.0))
    effective_elasticity = base_elasticity * urgency_factor

    # Bobot kerugian stok kedaluwarsa meningkat saat waktu makin sempit
    waste_weight = 0.85 if sisa_hari <= 7 else 0.65

    def evaluate_pct(pct: int) -> dict[str, Any] | None:
        nominal = int(round(harga_jual * (pct / 100.0)))
        harga_baru = harga_jual - nominal
        profit_unit = harga_baru - harga_modal
        if pct > 0 and (harga_baru <= harga_modal or profit_unit < batas_keuntungan_min):
            return None

        d_frac = pct / 100.0
        boost = 1.0 + effective_elasticity * d_frac * (1.0 - 0.35 * d_frac)
        base_demand = max(1, prediksi_penjualan) if prediksi_penjualan > 0 else max(1, int(round(stok * 0.15)))
        pred_terjual = min(stok, int(round(base_demand * boost))) if prediksi_penjualan > 0 else min(stok, int(round(base_demand * (boost - 1.0) * 1.4)))
        sisa_pred = max(0, stok - pred_terjual)

        total_profit = pred_terjual * profit_unit
        potensi_rugi_sisa = sisa_pred * harga_modal * waste_weight
        skor_bersih = total_profit - potensi_rugi_sisa

        return {
            "persentase_diskon": pct,
            "nominal_diskon": nominal,
            "harga_setelah_diskon": harga_baru,
            "estimasi_keuntungan_unit": profit_unit,
            "simulasi_terjual": pred_terjual,
            "simulasi_sisa": sisa_pred,
            "simulasi_total_profit": int(round(total_profit)),
            "skor_bersih": float(skor_bersih),
        }

    baseline_0 = evaluate_pct(0)
    assert baseline_0 is not None

    candidates: list[dict[str, Any]] = []
    for pct in range(1, 56):
        res = evaluate_pct(pct)
        if res is None:
            break
        candidates.append(res)

    if not candidates:
        return {
            **base_info,
            "jenis_rekomendasi": "non_diskon",
            "judul_rekomendasi": "Diskon Tidak Direkomendasikan (Batas Profit)",
            "ringkasan": (
                "Tidak ada persentase diskon yang memenuhi batas keuntungan minimum. "
                "Gunakan strategi bundling atau promosi non-potongan harga."
            ),
            "alternatif_tindakan": [
                "Bundling Produk dengan item terlaris",
                "Promo penjualan di etalase utama atau media sosial",
            ],
            "opsi_dibandingkan": [],
        }

    # Pilih kandidat terbaik: skor_bersih tertinggi, lalu diskon lebih kecil bila skor nyaris sama
    best = max(
        candidates,
        key=lambda c: (round(c["skor_bersih"], 2), -c["persentase_diskon"]),
    )

    # Cek apakah diskon benar-benar lebih baik daripada mempertahankan harga normal
    if best["skor_bersih"] <= baseline_0["skor_bersih"] + max(500.0, 0.02 * harga_modal * estimasi_tersisa):
        if tingkat_risiko in ("Tinggi", "Sedang") and estimasi_tersisa > 0:
            return {
                **base_info,
                "jenis_rekomendasi": "non_diskon",
                "judul_rekomendasi": "Diskon Tidak Direkomendasikan (Margin Terbatas)",
                "ringkasan": (
                    f"Margin produk ({_fmt_rp(margin_normal)}/unit) tidak cukup leluasa untuk memberi potongan harga yang efektif "
                    f"tanpa mendekati batas keuntungan minimum ({_fmt_rp(batas_keuntungan_min)}/unit). "
                    "Gunakan strategi non-diskon untuk mempercepat penjualan."
                ),
                "alternatif_tindakan": [
                    "Bundling Produk: paketkan dengan produk terlaris agar nilai transaksi tetap menarik",
                    "Promo Penjualan: tempatkan di etalase depan atau tawarkan paket beli lebih hemat",
                ],
                "opsi_dibandingkan": [baseline_0],
            }

        return {
            **base_info,
            "jenis_rekomendasi": "pertahankan_harga",
            "judul_rekomendasi": "Pertahankan Harga Normal atau Promo Ringan",
            "ringkasan": (
                "Berdasarkan perhitungan keuntungan dan sisa stok, menurunkan harga justru berpotensi "
                "mengurangi total profit dibanding mempertahankan harga normal dengan promosi display."
            ),
            "alternatif_tindakan": [
                "Pertahankan harga normal dan optimalkan penempatan rak",
                "Pertimbangkan bundling produk bila penjualan melambat dalam 2-3 hari",
            ],
            "opsi_dibandingkan": [baseline_0],
        }

    # Ambil 3 alternatif pembanding yang tersebar untuk transparansi perhitungan
    sample_indices = sorted(
        {
            0,
            max(0, candidates.index(best)),
            min(len(candidates) - 1, max(0, candidates.index(best) // 2)),
            len(candidates) - 1,
        }
    )
    compared = [baseline_0] + [candidates[i] for i in sample_indices if candidates[i]["persentase_diskon"] != 0]
    # Deduplicate & sort by discount pct
    seen_pct = set()
    opsi_dibandingkan = []
    for opt in sorted(compared, key=lambda x: x["persentase_diskon"]):
        if opt["persentase_diskon"] not in seen_pct:
            seen_pct.add(opt["persentase_diskon"])
            opsi_dibandingkan.append(opt)

    alternatif = [
        f"Terapkan diskon {best['persentase_diskon']}% secara bertahap dan pantau penjualan harian",
        "Kombinasikan dengan penempatan produk di area kasir atau label 'Segera Habis'",
    ]
    if best["simulasi_sisa"] > 0:
        alternatif.append("Jika stok masih tersisa mendekati H-2, kombinasikan dengan bundling produk")

    return {
        **base_info,
        "jenis_rekomendasi": "diskon",
        "judul_rekomendasi": f"Rekomendasi Diskon {best['persentase_diskon']}%",
        "persentase_diskon": best["persentase_diskon"],
        "nominal_diskon": best["nominal_diskon"],
        "harga_setelah_diskon": best["harga_setelah_diskon"],
        "estimasi_keuntungan_unit": best["estimasi_keuntungan_unit"],
        "simulasi_terjual_dengan_diskon": best["simulasi_terjual"],
        "simulasi_sisa_dengan_diskon": best["simulasi_sisa"],
        "ringkasan": (
            f"Dengan sisa {sisa_hari} hari dan estimasi {estimasi_tersisa} unit berisiko tidak terjual, "
            f"diskon {best['persentase_diskon']}% menjaga keuntungan {_fmt_rp(best['estimasi_keuntungan_unit'])}/unit "
            f"sambil membantu mempercepat penjualan menjadi sekitar {best['simulasi_terjual']} unit (simulasi)."
        ),
        "alternatif_tindakan": alternatif,
        "opsi_dibandingkan": opsi_dibandingkan[:4],
    }


def analyze_inventory(conn: sqlite3.Connection) -> dict[str, Any]:
    """
    Latih model Random Forest Regressor dari data historis penjualan di SQLite,
    evaluasi performa model secara transparan, lalu hasilkan prediksi & rekomendasi
    untuk seluruh produk aktif.
    """
    today = date.today()
    products_rows = conn.execute(
        "SELECT * FROM products ORDER BY tanggal_kedaluwarsa ASC, id ASC"
    ).fetchall()
    products = [dict(r) for r in products_rows]

    sales_rows = conn.execute(
        "SELECT product_id, tanggal, jumlah, is_simulated FROM sales ORDER BY tanggal ASC"
    ).fetchall()

    # Kelompokkan penjualan harian per produk
    sales_by_product: dict[int, dict[date, int]] = {}
    simulated_count_by_product: dict[int, int] = {}
    real_count_by_product: dict[int, int] = {}
    total_real_records = 0
    total_sim_records = 0

    for row in sales_rows:
        pid = int(row["product_id"])
        sale_day = date.fromisoformat(row["tanggal"])
        qty = int(row["jumlah"])
        is_sim = int(row["is_simulated"])

        sales_by_product.setdefault(pid, {})
        sales_by_product[pid][sale_day] = sales_by_product[pid].get(sale_day, 0) + qty

        if is_sim:
            simulated_count_by_product[pid] = simulated_count_by_product.get(pid, 0) + 1
            total_sim_records += 1
        else:
            real_count_by_product[pid] = real_count_by_product.get(pid, 0) + 1
            total_real_records += 1

    # Susun dataset panel harian untuk melatih Random Forest Regressor
    X_records: list[tuple[date, list[float], float]] = []
    product_buffers: dict[int, list[float]] = {}
    category_daily_rates: dict[str, list[float]] = {}

    for prod in products:
        pid = int(prod["id"])
        prod_sales = sales_by_product.get(pid, {})
        if not prod_sales:
            product_buffers[pid] = []
            continue

        start_day = min(prod_sales.keys())
        end_day = max(today - timedelta(days=1), max(prod_sales.keys()))
        if end_day < start_day:
            end_day = start_day

        total_days = (end_day - start_day).days + 1
        buffer: list[float] = []

        for offset in range(total_days):
            cur_day = start_day + timedelta(days=offset)
            qty = float(prod_sales.get(cur_day, 0))
            if offset >= 7:
                feats = _build_feature_row(prod, cur_day, buffer)
                X_records.append((cur_day, feats, qty))
            buffer.append(qty)

        # Tambahkan penjualan hari ini ke buffer jika sudah ada catatan hari ini
        if today in prod_sales:
            buffer.append(float(prod_sales[today]))

        product_buffers[pid] = buffer
        if buffer:
            category_daily_rates.setdefault(prod["kategori"], []).append(float(np.mean(buffer[-30:])))

    overall_daily_rates = [v for vals in category_daily_rates.values() for v in vals]
    global_fallback_rate = float(np.mean(overall_daily_rates)) if overall_daily_rates else 1.5

    # Latih & evaluasi Random Forest Regressor
    model: RandomForestRegressor | None = None
    val_mae: float | None = None
    val_r2: float | None = None
    training_samples = len(X_records)

    if training_samples >= 10:
        X_records.sort(key=lambda item: item[0])
        X_all = np.array([item[1] for item in X_records], dtype=float)
        y_all = np.array([item[2] for item in X_records], dtype=float)

        if training_samples >= 30:
            split_idx = int(training_samples * 0.8)
            eval_model = RandomForestRegressor(
                n_estimators=120,
                max_depth=8,
                min_samples_leaf=2,
                random_state=42,
            )
            eval_model.fit(X_all[:split_idx], y_all[:split_idx])
            y_pred_val = eval_model.predict(X_all[split_idx:])
            val_mae = round(float(mean_absolute_error(y_all[split_idx:], y_pred_val)), 2)
            val_r2 = round(float(r2_score(y_all[split_idx:], y_pred_val)), 3)

        model = RandomForestRegressor(
            n_estimators=120,
            max_depth=8,
            min_samples_leaf=2,
            random_state=42,
        )
        model.fit(X_all, y_all)

    # Prediksi per produk untuk sisa hari menuju tanggal kedaluwarsa
    analyzed_products: list[dict[str, Any]] = []
    risk_counts = {"Tinggi": 0, "Sedang": 0, "Rendah": 0}

    for prod in products:
        pid = int(prod["id"])
        expiry_date = date.fromisoformat(prod["tanggal_kedaluwarsa"])
        sisa_hari = (expiry_date - today).days
        stok = int(prod["stok"])

        buffer = list(product_buffers.get(pid, []))
        real_cnt = real_count_by_product.get(pid, 0)
        sim_cnt = simulated_count_by_product.get(pid, 0)

        is_cold_start = len(buffer) < 5
        if is_cold_start:
            cat_rates = category_daily_rates.get(prod["kategori"], [])
            cat_rate = float(np.mean(cat_rates)) if cat_rates else global_fallback_rate
            effective_buffer = [cat_rate] * 30 if not buffer else ([cat_rate] * (14 - len(buffer)) + buffer)
        else:
            effective_buffer = buffer

        if real_cnt > 0 and sim_cnt == 0:
            sumber_data_label = "Data Penjualan Aktual"
            is_simulated_data = False
        elif real_cnt > 0 and sim_cnt > 0:
            sumber_data_label = "Campuran Data Aktual & Simulasi Demo"
            is_simulated_data = True
        elif sim_cnt > 0:
            sumber_data_label = "Data Simulasi Demo"
            is_simulated_data = True
        else:
            sumber_data_label = "Simulasi Baseline Kategori (Produk Baru)"
            is_simulated_data = True

        # Hitung prediksi penjualan selama sisa masa penyimpanan
        if sisa_hari < 0:
            prediksi_penjualan = 0
        else:
            forecast_days = 1 if sisa_hari == 0 else min(sisa_hari, 90)
            sim_buf = list(effective_buffer)
            total_pred = 0.0

            if model is not None:
                for d_offset in range(0 if sisa_hari == 0 else 1, (1 if sisa_hari == 0 else forecast_days + 1)):
                    f_day = today + timedelta(days=d_offset)
                    feat_row = np.array([_build_feature_row(prod, f_day, sim_buf)], dtype=float)
                    day_pred = max(0.0, float(model.predict(feat_row)[0]))
                    total_pred += day_pred
                    sim_buf.append(day_pred)
                if sisa_hari > 90 and forecast_days > 0:
                    avg_daily = total_pred / forecast_days
                    total_pred += avg_daily * (sisa_hari - 90)
            else:
                avg_daily = float(np.mean(effective_buffer[-14:])) if effective_buffer else global_fallback_rate
                total_pred = avg_daily * max(1, sisa_hari)

            prediksi_penjualan = max(0, int(round(total_pred)))

        estimasi_tersisa = max(0, stok - prediksi_penjualan)
        tingkat_risiko = _determine_risk(stok, sisa_hari, estimasi_tersisa)
        risk_counts[tingkat_risiko] += 1

        rekomendasi = optimize_discount(
            product=prod,
            sisa_hari=sisa_hari,
            prediksi_penjualan=prediksi_penjualan,
            estimasi_tersisa=estimasi_tersisa,
            tingkat_risiko=tingkat_risiko,
        )

        analyzed_products.append(
            {
                **prod,
                "sisa_hari": sisa_hari,
                "prediksi_penjualan": prediksi_penjualan,
                "estimasi_stok_tersisa": estimasi_tersisa,
                "tingkat_risiko": tingkat_risiko,
                "sumber_data_label": sumber_data_label,
                "is_simulated_data": is_simulated_data,
                "jumlah_riwayat_aktual": real_cnt,
                "jumlah_riwayat_simulasi": sim_cnt,
                "rata_penjualan_harian": round(float(np.mean(effective_buffer[-30:])), 2)
                if effective_buffer
                else 0.0,
                "rekomendasi": rekomendasi,
            }
        )

    # Urutkan dashboard: risiko tinggi dulu, lalu sisa hari paling sedikit
    risk_order = {"Tinggi": 0, "Sedang": 1, "Rendah": 2}
    analyzed_products.sort(key=lambda p: (risk_order.get(p["tingkat_risiko"], 3), p["sisa_hari"], p["id"]))

    return {
        "summary": {
            "total_produk": len(analyzed_products),
            "risiko_tinggi": risk_counts["Tinggi"],
            "risiko_sedang": risk_counts["Sedang"],
            "risiko_rendah": risk_counts["Rendah"],
        },
        "products": analyzed_products,
        "ml_info": {
            "algoritma": "Random Forest Regressor (Scikit-learn)",
            "model_terlatih": model is not None,
            "jumlah_sampel_latih": training_samples,
            "jumlah_catatan_aktual": total_real_records,
            "jumlah_catatan_simulasi": total_sim_records,
            "mae_validasi": val_mae,
            "r2_validasi": val_r2,
            "terakhir_diperbarui": datetime.now().isoformat(timespec="seconds"),
            "catatan_transparansi": (
                "Model Random Forest memprediksi jumlah unit terjual dari pola historis penjualan. "
                "Rekomendasi diskon dihitung terpisah menggunakan simulasi optimasi keuntungan & elastisitas."
            ),
        },
    }
