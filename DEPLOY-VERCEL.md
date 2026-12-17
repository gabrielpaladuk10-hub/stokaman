# StokAman — Deploy ke Vercel

## Isi perubahan
- Frontend React + Vite tetap menggunakan UI dan fitur dari source asli.
- Flask API dijalankan sebagai Vercel Python Function melalui `api/index.py`.
- Request `/api/*` diarahkan ke Flask; frontend memakai URL relatif `/api`.
- `backend/database.py` membaca `STOKAMAN_DB_PATH`; pada Vercel diarahkan ke `/tmp/stokaman.db`.

## Cara upload
1. Ekstrak ZIP ini.
2. Upload/replace isi folder proyek ke repository GitHub `gabrielpaladuk10-hub/stokaman` (jangan upload folder pembungkus tambahan; `vercel.json` harus di root repository).
3. Di Vercel pilih **Add New → Project**, import repository GitHub tersebut.
4. Pada konfigurasi project, biarkan **Root Directory** = `./` (root repository).
5. Framework Preset: **Other**. Build Command dan Output Directory sudah ditentukan oleh `vercel.json`.
6. Deploy.

## Penting tentang database
Deployment ini adalah mode demo: Vercel Function menggunakan SQLite di `/tmp`. Isi database bisa hilang saat instance/serverless function diganti atau cold start, dan tidak dibagi secara andal antar-instance. Jangan gunakan untuk data stok/penjualan sungguhan sebelum database dipindahkan ke layanan database persisten (misalnya PostgreSQL/Neon atau Turso) dan adapter backend disesuaikan.

## Jika build gagal
- Pastikan Root Directory Vercel adalah root repository, bukan `frontend/`.
- Pastikan `requirements.txt`, `vercel.json`, `api/`, `backend/`, dan `frontend/` terlihat di root.
- Lihat Deployment → Build Logs untuk error spesifik.

## Jalankan lokal
Terminal 1:
```bash
cd backend
pip install -r requirements.txt
python app.py
```
Terminal 2:
```bash
cd frontend
npm ci
npm run dev
```
