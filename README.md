# StokAman

**"Pantau Stok, Hindari Overstock."**

Website pemantauan stok berbasis AI untuk membantu pemilik UMKM mengelola stok produk, memprediksi penjualan sebelum tanggal kedaluwarsa menggunakan **Random Forest Regressor (Scikit-learn)**, dan memberikan rekomendasi diskon optimal berbasis keuntungan.

## Teknologi

- **Frontend:** React + Vite (`frontend/`)
- **Backend:** Python Flask (`backend/`)
- **Machine Learning:** Scikit-learn `RandomForestRegressor` (`backend/ml_engine.py`)
- **Database:** SQLite (`backend/stokaman.db`)

## Cara Menjalankan

### 1. Jalankan Backend (Flask + ML + SQLite)

```powershell
cd backend
.\.venv\Scripts\python.exe app.py
```

Server API berjalan di `http://127.0.0.1:5000` dan juga langsung melayani hasil build frontend (`frontend/dist`) jika sudah dibuild.

### 2. Jalankan Frontend React (Mode Pengembangan)

```powershell
cd frontend
npm install
npm run dev
```

Frontend Vite berjalan di `http://localhost:5173` (dengan proxy `/api` ke Flask di port `5000`).

Untuk build produksi ke `frontend/dist`:

```powershell
cd frontend
npm run build
```

## Deploy ke Vercel
Lihat [DEPLOY-VERCEL.md](./DEPLOY-VERCEL.md). Pilih Root Directory repository (`./`), bukan `frontend/`, karena deployment membutuhkan folder `api/` dan `backend/`.

**Catatan database:** konfigurasi Vercel ini memakai SQLite di `/tmp` untuk demo saja. Gunakan database persisten eksternal sebelum menyimpan data produksi.
