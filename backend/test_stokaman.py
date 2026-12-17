import unittest
from datetime import date, timedelta

from app import app


class StokAmanTestCase(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_dashboard_ml_and_crud_flow(self):
        # 1. Dashboard + Random Forest prediction check
        res = self.client.get("/api/dashboard")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()

        self.assertIn("summary", data)
        self.assertIn("products", data)
        self.assertIn("ml_info", data)
        self.assertTrue(data["ml_info"]["model_terlatih"])
        self.assertGreater(data["ml_info"]["jumlah_sampel_latih"], 300)
        self.assertEqual(
            data["summary"]["total_produk"],
            data["summary"]["risiko_tinggi"]
            + data["summary"]["risiko_sedang"]
            + data["summary"]["risiko_rendah"],
        )

        # Print diagnostic table for verification
        for p in data["products"]:
            rec = p["rekomendasi"]
            print(
                f"{p['nama']} | stok={p['stok']} | sisa={p['sisa_hari']}d | "
                f"pred={p['prediksi_penjualan']} | est_sisa={p['estimasi_stok_tersisa']} | "
                f"risiko={p['tingkat_risiko']} | rec={rec['jenis_rekomendasi']} "
                f"({rec['persentase_diskon']}%) | harga_baru={rec['harga_setelah_diskon']} | "
                f"profit={rec['estimasi_keuntungan_unit']}"
            )
            if rec["jenis_rekomendasi"] == "diskon":
                self.assertGreater(rec["harga_setelah_diskon"], p["harga_modal"])
                self.assertGreaterEqual(
                    rec["estimasi_keuntungan_unit"],
                    rec["batas_keuntungan_minimum"],
                )

        # Ensure thin-margin product triggers non-discount recommendation
        yogurt = next(
            (p for p in data["products"] if "Yogurt Mangga" in p["nama"]), None
        )
        self.assertIsNotNone(yogurt)
        self.assertEqual(yogurt["rekomendasi"]["jenis_rekomendasi"], "non_diskon")

        # 2. Create product
        expiry = (date.today() + timedelta(days=8)).isoformat()
        res_create = self.client.post(
            "/api/products",
            json={
                "nama": "Donat Kentang Uji",
                "kategori": "Roti & Kue",
                "stok": 40,
                "harga_jual": 8000,
                "harga_modal": 4500,
                "tanggal_kedaluwarsa": expiry,
            },
        )
        self.assertEqual(res_create.status_code, 201)
        new_id = res_create.get_json()["product"]["id"]

        try:
            # 3. Record manual sale (past month)
            past_date = (date.today() - timedelta(days=35)).isoformat()
            res_sale = self.client.post(
                "/api/sales",
                json={"product_id": new_id, "tanggal": past_date, "jumlah": 5},
            )
            self.assertEqual(res_sale.status_code, 201)
            self.assertEqual(res_sale.get_json()["stok_baru"], 35)

            # 4. Reject over-stock sale
            res_over = self.client.post(
                "/api/sales",
                json={
                    "product_id": new_id,
                    "tanggal": date.today().isoformat(),
                    "jumlah": 999,
                },
            )
            self.assertEqual(res_over.status_code, 400)

            # 5. Update product
            res_edit = self.client.put(
                f"/api/products/{new_id}",
                json={
                    "nama": "Donat Kentang Edit",
                    "kategori": "Roti & Kue",
                    "stok": 30,
                    "harga_jual": 8500,
                    "harga_modal": 4500,
                    "tanggal_kedaluwarsa": expiry,
                },
            )
            self.assertEqual(res_edit.status_code, 200)

            # 6. Sales history check
            res_hist = self.client.get(f"/api/sales?product_id={new_id}")
            self.assertEqual(res_hist.status_code, 200)
            sales = res_hist.get_json()["sales"]
            self.assertEqual(len(sales), 1)
            self.assertEqual(sales[0]["jumlah"], 5)
            self.assertEqual(sales[0]["is_simulated"], 0)
        finally:
            # 7. Delete test product so DB stays clean
            res_del = self.client.delete(f"/api/products/{new_id}")
            self.assertEqual(res_del.status_code, 200)

        # 8. Built React index served at /
        res_root = self.client.get("/")
        self.assertEqual(res_root.status_code, 200)
        self.assertIn(b"StokAman", res_root.data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
