"""
TEMUVENDOR BACKEND — REST API Server (Flask)
Platform Perencana Anggaran & Pencocokan Paket Vendor Pernikahan Otomatis
Berbasis Machine Learning untuk Pemberdayaan Ekosistem UMKM Kreatif

Tim ROOT OR ROTI | KOPMA EXPO 2026 (Subtema: Teknologi & Digitalisasi)
Anggota: Najwan Dzimar (Ketua), Faruq Al Jihad Awalia Putra, Fazlee Khayru Aozora
"""

import os
import sqlite3
from flask import Flask, request, jsonify

from src.data_engineering.etl_pipeline import run_etl, DB_PATH
from src.data_mining.clustering import run_vendor_clustering
from src.machine_learning.recommender_optimizer import (
    racik_paket_pernikahan,
    GAYA_LIST,
    KATEGORI_DEFAULT,
)
from src.services.escrow_service import hitung_rincian_escrow, buat_pesanan_escrow

app = Flask(__name__)


def init_pipeline():
    """Memastikan basis data SQLite sudah melalui tahap ETL & K-Means Clustering."""
    if not os.path.exists(DB_PATH):
        run_etl()
        run_vendor_clustering()


@app.after_request
def add_cors_headers(response):
    """Mengizinkan akses lintas-origin (CORS) dari server frontend terpisah."""
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


def _get_daftar_kota():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT DISTINCT kota FROM vendors ORDER BY kota").fetchall()
    conn.close()
    return [r[0] for r in rows]


@app.route("/api/health", methods=["GET"])
def api_health():
    init_pipeline()
    return jsonify({
        "status": "ok",
        "service": "TemuVendor Backend API",
        "tim": "ROOT OR ROTI",
        "subtema": "Teknologi & Digitalisasi (KOPMA EXPO 2026)",
    })


@app.route("/api/config", methods=["GET"])
def api_config():
    """Mengembalikan konfigurasi pilihan kota, gaya pernikahan, & kategori vendor."""
    init_pipeline()
    return jsonify({
        "kota_list": _get_daftar_kota(),
        "gaya_list": GAYA_LIST,
        "kategori_list": KATEGORI_DEFAULT,
    })


@app.route("/api/vendors", methods=["GET"])
def api_vendors():
    """Mengembalikan katalog vendor UMKM terverifikasi beserta hasil klaster K-Means."""
    init_pipeline()
    kota = request.args.get("kota", "").strip()
    kategori = request.args.get("kategori", "").strip()
    klaster = request.args.get("klaster", "").strip()

    query = "SELECT * FROM vendors WHERE 1=1"
    params = []
    if kota:
        query += " AND LOWER(kota) = LOWER(?)"
        params.append(kota)
    if kategori:
        query += " AND LOWER(kategori) = LOWER(?)"
        params.append(kategori)
    if klaster:
        query += " AND LOWER(klaster_harga) = LOWER(?)"
        params.append(klaster)

    query += " ORDER BY kota, kategori, harga"

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = [dict(r) for r in conn.execute(query, params).fetchall()]
    conn.close()

    return jsonify({
        "total": len(rows),
        "vendors": rows,
    })


@app.route("/api/rekomendasi", methods=["POST", "OPTIONS"])
def api_rekomendasi():
    """Menjalankan mesin Recommendation System + Constraint Optimization (<= pagu dana)."""
    if request.method == "OPTIONS":
        return ("", 204)

    init_pipeline()
    payload = request.get_json(silent=True) or {}
    kota = payload.get("kota", "Tasikmalaya")
    jumlah_tamu = int(payload.get("jumlah_tamu", 300))
    pagu_anggaran = int(payload.get("pagu_anggaran", 45_000_000))
    gaya_pernikahan = payload.get("gaya_pernikahan", "Adat Sunda Modern")
    kategori_dipilih = payload.get("kategori") or KATEGORI_DEFAULT

    hasil = racik_paket_pernikahan(
        kota=kota,
        jumlah_tamu=jumlah_tamu,
        pagu_anggaran=pagu_anggaran,
        gaya_pernikahan=gaya_pernikahan,
        kategori_dipilih=kategori_dipilih,
    )
    return jsonify(hasil)


@app.route("/api/escrow/preview", methods=["POST", "OPTIONS"])
def api_escrow_preview():
    """Menghitung simulasi rincian DP bertahap & biaya keamanan Escrow (tanpa biaya langganan)."""
    if request.method == "OPTIONS":
        return ("", 204)

    payload = request.get_json(silent=True) or {}
    total_harga = int(payload.get("total_harga_paket", 0))
    pagu_anggaran = int(payload.get("pagu_anggaran", total_harga))
    return jsonify(hitung_rincian_escrow(total_harga, pagu_anggaran))


@app.route("/api/bookings", methods=["GET", "POST", "OPTIONS"])
def api_bookings():
    """Menyimpan pesanan paket pernikahan via Escrow (POST) atau melihat riwayat pesanan (GET)."""
    if request.method == "OPTIONS":
        return ("", 204)

    init_pipeline()
    if request.method == "GET":
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM bookings ORDER BY booking_id DESC LIMIT 20"
            ).fetchall()
        ]
        conn.close()
        return jsonify({"total": len(rows), "bookings": rows})

    payload = request.get_json(silent=True) or {}
    vendors = payload.get("vendors") or []
    if not vendors:
        return jsonify({"sukses": False, "pesan": "Daftar vendor pada paket tidak boleh kosong."}), 400

    tx = buat_pesanan_escrow(
        nama_pemesan=payload.get("nama_pemesan", "Calon Pengantin"),
        kontak_wa=payload.get("kontak_wa", "081234567890"),
        kota=payload.get("kota", "Tasikmalaya"),
        tanggal_pernikahan=payload.get("tanggal_pernikahan", "2027-06-15"),
        jumlah_tamu=int(payload.get("jumlah_tamu", 300)),
        gaya_pernikahan=payload.get("gaya_pernikahan", "Adat Sunda Modern"),
        pagu_anggaran=int(payload.get("pagu_anggaran", 45_000_000)),
        opsi_paket=payload.get("opsi_paket", "Opsi 2 • Paket Seimbang"),
        vendors=vendors,
        metode_pembayaran=payload.get("metode_pembayaran", "QRIS"),
    )
    return jsonify({"sukses": True, "transaksi": tx}), 201


if __name__ == "__main__":
    init_pipeline()
    print("[TemuVendor Backend] REST API aktif di http://127.0.0.1:5000")
    app.run(debug=True, host="127.0.0.1", port=5000)
