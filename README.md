# TemuVendor — Arsitektur Terpisah Frontend & Backend

**Judul:** Platform Perencana Anggaran & Pencocokan Paket Vendor Pernikahan Otomatis Berbasis Machine Learning untuk Pemberdayaan Ekosistem UMKM Kreatif  
**Tim:** ROOT OR ROTI (Najwan Dzimar, Faruq Al Jihad Awalia Putra, Fazlee Khayru Aozora)  
**Kompetisi:** KOPMA EXPO 2026 — Subtema Teknologi & Digitalisasi

## Struktur Folder (Frontend & Backend Terpisah)
- `backend/` — Server REST API (Flask + CORS), Pipeline Data Engineering (ETL), Data Mining (K-Means Clustering), Machine Learning (Recommendation System + Constraint Optimization), Layanan Escrow Non-Langganan, serta Database SQLite.
- `frontend/` — Antarmuka Web mandiri (HTML5, CSS3, Vanilla JavaScript `fetch()`) tanpa ketergantungan template server, berkomunikasi penuh dengan `backend/` via JSON REST API.

## Daftar Endpoint Backend REST API (`http://127.0.0.1:5000`)
| Method | Endpoint | Fungsi |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Cek status server backend |
| `GET` | `/api/config` | Daftar kota, gaya pernikahan, & kategori vendor |
| `GET` | `/api/vendors` | Katalog vendor UMKM + hasil klaster K-Means (mendukung filter `?kota=&kategori=&klaster=`) |
| `POST` | `/api/rekomendasi` | Meracik 3 opsi paket pernikahan AI (`<= pagu_anggaran`) |
| `POST` | `/api/escrow/preview` | Simulasi DP aman 20% & biaya layanan Escrow 1,5% |
| `POST` | `/api/bookings` | Simpan pesanan paket & buat kode transaksi Escrow |
| `GET` | `/api/bookings` | Riwayat transaksi Escrow terbaru |

## Cara Menjalankan (2 Terminal Terpisah)

### Terminal 1 — Jalankan Backend (Port `5000`)
```bash
cd TemuVendor/backend
pip install -r requirements.txt

# Opsional: Uji alur ETL -> Clustering -> ML -> Escrow di terminal
python run_demo.py

# Jalankan REST API Server
python app.py
```

### Terminal 2 — Jalankan Frontend (Port `5500`)
```bash
cd TemuVendor/frontend
python -m http.server 5500
```
Lalu buka browser dan akses: **`http://127.0.0.1:5500`**
