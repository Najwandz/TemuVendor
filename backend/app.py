"""
TEMUVENDOR BACKEND — REST API Server (Flask)
Tim ROOT OR ROTI | KOPMA EXPO 2026 (Subtema: Teknologi & Digitalisasi)
"""

import os
import re
import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify

from src.data_engineering.etl_pipeline import run_etl, DB_PATH, normalisasi_kategori
from src.data_mining.clustering import run_vendor_clustering
from src.machine_learning.recommender_optimizer import (
    racik_paket_pernikahan,
    GAYA_LIST,
    KATEGORI_DEFAULT,
)
from src.services.escrow_service import hitung_rincian_escrow, buat_pesanan_escrow
from src.services.auth_service import (
    seed_demo_users,
    register_user,
    login_user,
    get_user_status,
    expire_trial_for_demo,
)

app = Flask(__name__)


def init_pipeline():
    if not os.path.exists(DB_PATH):
        run_etl(db_path=DB_PATH)
        run_vendor_clustering(db_path=DB_PATH)
    seed_demo_users(db_path=DB_PATH)


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


def _get_daftar_kota():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT DISTINCT kota FROM vendors ORDER BY kota").fetchall()
    conn.close()
    return [r[0] for r in rows]


@app.route("/", methods=["GET"])
def root_home():
    init_pipeline()
    return jsonify({
        "status": "ok",
        "service": "TemuVendor Backend REST API",
        "tim": "ROOT OR ROTI",
        "endpoints": [
            "/api/health",
            "/api/config",
            "/api/vendors",
            "/api/rekomendasi",
            "/api/auth/login",
            "/api/auth/register",
            "/api/vendor/listings",
            "/api/bookings",
        ],
    })


@app.route("/api/health", methods=["GET"])
def api_health():
    init_pipeline()
    return jsonify({"status": "ok", "service": "TemuVendor Backend API"})


@app.route("/api/config", methods=["GET"])
def api_config():
    init_pipeline()
    return jsonify({
        "kota_list": _get_daftar_kota(),
        "gaya_list": GAYA_LIST,
        "kategori_list": KATEGORI_DEFAULT,
    })


# ==================== AUTENTIKASI & TRIAL 1 HARI ====================
@app.route("/api/auth/register", methods=["POST", "OPTIONS"])
def api_register():
    if request.method == "OPTIONS":
        return ("", 204)
    init_pipeline()
    p = request.get_json(silent=True) or {}
    res = register_user(
        nama=p.get("nama", ""),
        email=p.get("email", ""),
        password=p.get("password", ""),
        role=p.get("role", "customer"),
        db_path=DB_PATH,
    )
    return jsonify(res), (201 if res["sukses"] else 400)


@app.route("/api/auth/login", methods=["POST", "OPTIONS"])
def api_login():
    if request.method == "OPTIONS":
        return ("", 204)
    init_pipeline()
    p = request.get_json(silent=True) or {}
    res = login_user(
        email=p.get("email", ""),
        password=p.get("password", ""),
        db_path=DB_PATH,
    )
    return jsonify(res), (200 if res["sukses"] else 401)


@app.route("/api/auth/status/<int:user_id>", methods=["GET"])
def api_auth_status(user_id):
    init_pipeline()
    user = get_user_status(user_id, db_path=DB_PATH)
    if not user:
        return jsonify({"sukses": False, "pesan": "Akun tidak ditemukan."}), 404
    return jsonify({"sukses": True, "user": user})


@app.route("/api/auth/demo-expire-trial/<int:user_id>", methods=["POST", "OPTIONS"])
def api_demo_expire_trial(user_id):
    if request.method == "OPTIONS":
        return ("", 204)
    init_pipeline()
    user = expire_trial_for_demo(user_id, db_path=DB_PATH)
    if not user:
        return jsonify({"sukses": False, "pesan": "Akun tidak ditemukan."}), 404
    return jsonify({"sukses": True, "user": user})


@app.route("/api/subscription/dummy-pay", methods=["POST", "OPTIONS"])
def api_dummy_subscription_pay():
    if request.method == "OPTIONS":
        return ("", 204)
    return jsonify({
        "sukses": False,
        "blocked": True,
        "pesan": (
            "Masa trial 1 hari Anda telah berakhir. Pembayaran langganan saat ini masih "
            "berstatus SIMULASI (DUMMY), sehingga akses belum dapat dibuka."
        ),
    }), 402


# ==================== PORTAL VENDOR (JUAL PAKET PERNIKAHAN) ====================
@app.route("/api/vendor/listings", methods=["GET", "POST", "OPTIONS"])
def api_vendor_listings():
    if request.method == "OPTIONS":
        return ("", 204)
    init_pipeline()

    if request.method == "GET":
        owner_id = request.args.get("owner_user_id", type=int)
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        if owner_id:
            rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM vendors WHERE owner_user_id = ? ORDER BY vendor_id DESC",
                    (owner_id,),
                ).fetchall()
            ]
        else:
            rows = []
        conn.close()
        return jsonify({"total": len(rows), "vendors": rows})

    p = request.get_json(silent=True) or {}
    owner_id = p.get("owner_user_id")
    nama_vendor = str(p.get("nama_vendor", "")).strip()
    kategori = normalisasi_kategori(str(p.get("kategori", "Katering")))
    kota = str(p.get("kota", "Tasikmalaya")).strip().title()
    gaya = str(p.get("gaya_pernikahan", "Adat Sunda Modern")).strip()
    harga = int(p.get("harga", 0))
    kapasitas = int(p.get("kapasitas_maks", 300))
    spesifikasi = str(p.get("spesifikasi", "")).strip()
    whatsapp = re.sub(r"[^\d]", "", str(p.get("whatsapp", "")))
    instagram = str(p.get("instagram", "")).strip()
    if instagram and not instagram.startswith("@"):
        instagram = "@" + instagram

    if not nama_vendor or harga <= 0 or not spesifikasi:
        return jsonify({"sukses": False, "pesan": "Nama brand, harga, dan spesifikasi wajib diisi."}), 400

    kode = f"MITRA-{datetime.now().strftime('%H%M%S')}"
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO vendors (
            kode_vendor, nama_vendor, kategori, kota, gaya_pernikahan,
            harga, kapasitas_maks, spesifikasi, rating, jumlah_ulasan,
            terverifikasi, klaster_harga, sumber_data, whatsapp, instagram, owner_user_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 5.0, 1, 1, 'Seimbang', 'Portal Vendor', ?, ?, ?)
        """,
        (kode, nama_vendor, kategori, kota, gaya, harga, kapasitas, spesifikasi, whatsapp, instagram, owner_id),
    )
    conn.commit()
    conn.close()

    run_vendor_clustering(db_path=DB_PATH)
    return jsonify({
        "sukses": True,
        "kode_vendor": kode,
        "pesan": "Paket vendor pernikahan berhasil ditayangkan!",
    }), 201


# ==================== KATALOG, REKOMENDASI ML, & ESCROW ====================
@app.route("/api/vendors", methods=["GET"])
def api_vendors():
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
    return jsonify({"total": len(rows), "vendors": rows})


@app.route("/api/rekomendasi", methods=["POST", "OPTIONS"])
def api_rekomendasi():
    if request.method == "OPTIONS":
        return ("", 204)
    init_pipeline()
    payload = request.get_json(silent=True) or {}
    hasil = racik_paket_pernikahan(
        kota=payload.get("kota", "Tasikmalaya"),
        jumlah_tamu=int(payload.get("jumlah_tamu", 300)),
        pagu_anggaran=int(payload.get("pagu_anggaran", 45_000_000)),
        gaya_pernikahan=payload.get("gaya_pernikahan", "Adat Sunda Modern"),
        kategori_dipilih=payload.get("kategori") or KATEGORI_DEFAULT,
        db_path=DB_PATH,
    )
    return jsonify(hasil)


@app.route("/api/escrow/preview", methods=["POST", "OPTIONS"])
def api_escrow_preview():
    if request.method == "OPTIONS":
        return ("", 204)
    payload = request.get_json(silent=True) or {}
    total_harga = int(payload.get("total_harga_paket", 0))
    pagu_anggaran = int(payload.get("pagu_anggaran", total_harga))
    return jsonify(hitung_rincian_escrow(total_harga, pagu_anggaran))


@app.route("/api/bookings", methods=["GET", "POST", "OPTIONS"])
def api_bookings():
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
        db_path=DB_PATH,
    )
    return jsonify({"sukses": True, "transaksi": tx}), 201


if __name__ == "__main__":
    init_pipeline()
    print("[TemuVendor Backend] REST API aktif di http://127.0.0.1:5000")
    app.run(debug=False, use_reloader=False, host="127.0.0.1", port=5000)