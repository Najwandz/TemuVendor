"""
LAYANAN TRANSAKSI ESCROW & MODEL BISNIS NON-LANGGANAN (SESUAI BMC TEMUVENDOR)
- Biaya simulasi bagi calon pengantin : Rp 0 (100% Gratis)
- DP bertahap aman via Escrow         : 20% dari total paket
- Biaya layanan keamanan Escrow       : 1.5% (BMC: 1%-2%)
- Komisi pemesanan vendor UMKM        : 7% success-based (BMC: 5%-10%, tanpa iuran bulanan)
"""

import os
import random
import sqlite3
import string
from datetime import datetime
from typing import Dict, List, Any

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DB_PATH = os.path.join(BASE_DIR, "database", "temuvendor.db")

DP_RATE = 0.20          # 20% DP awal diamankan di Escrow
ESCROW_FEE_RATE = 0.015 # 1.5% biaya administrasi Escrow (BMC: 1%-2%)
VENDOR_COMM_RATE = 0.07 # 7% komisi dari vendor saat transaksi sukses (BMC: 5%-10%)


def hitung_rincian_escrow(total_harga_paket: int, pagu_anggaran: int) -> Dict[str, int]:
    """Menghitung rincian pembayaran transparan sesuai Revenue Streams BMC TemuVendor."""
    dp_escrow = int(round(total_harga_paket * DP_RATE))
    biaya_escrow = int(round(dp_escrow * ESCROW_FEE_RATE))
    total_bayar_dp = dp_escrow + biaya_escrow
    estimasi_komisi_vendor = int(round(total_harga_paket * VENDOR_COMM_RATE))
    return {
        "biaya_simulasi_pengguna": 0,
        "total_harga_paket": int(total_harga_paket),
        "sisa_anggaran": max(0, int(pagu_anggaran) - int(total_harga_paket)),
        "dp_escrow": dp_escrow,
        "biaya_escrow": biaya_escrow,
        "total_bayar_dp": total_bayar_dp,
        "pelunasan_hari_h": int(total_harga_paket) - dp_escrow,
        "estimasi_komisi_vendor": estimasi_komisi_vendor,
    }


def buat_pesanan_escrow(
    nama_pemesan: str,
    kontak_wa: str,
    kota: str,
    tanggal_pernikahan: str,
    jumlah_tamu: int,
    gaya_pernikahan: str,
    pagu_anggaran: int,
    opsi_paket: str,
    vendors: List[Dict[str, Any]],
    metode_pembayaran: str = "QRIS",
    db_path: str = DB_PATH,
) -> Dict[str, Any]:
    """Menyimpan pesanan paket pernikahan lintas vendor ke SQLite dengan kode transaksi Escrow."""
    total_harga = sum(int(v["harga"]) for v in vendors)
    rincian = hitung_rincian_escrow(total_harga, pagu_anggaran)

    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=5))
    kode_tx = f"TV-{datetime.now().strftime('%Y%m%d')}-{suffix}"

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO bookings (
            kode_transaksi, nama_pemesan, kontak_wa, kota, tanggal_pernikahan,
            jumlah_tamu, gaya_pernikahan, pagu_anggaran, opsi_paket,
            total_harga_paket, sisa_anggaran, dp_escrow, biaya_escrow,
            estimasi_komisi_umkm, metode_pembayaran, status_escrow
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            kode_tx, nama_pemesan.strip(), kontak_wa.strip(), kota, tanggal_pernikahan,
            int(jumlah_tamu), gaya_pernikahan, int(pagu_anggaran), opsi_paket,
            rincian["total_harga_paket"], rincian["sisa_anggaran"],
            rincian["dp_escrow"], rincian["biaya_escrow"],
            rincian["estimasi_komisi_vendor"], metode_pembayaran, "ESCROW_TERKUNCI",
        ),
    )
    booking_id = cur.lastrowid

    for v in vendors:
        cur.execute(
            """
            INSERT INTO booking_items (booking_id, vendor_id, kategori, nama_vendor, harga)
            VALUES (?, ?, ?, ?, ?)
            """,
            (booking_id, int(v["vendor_id"]), v["kategori"], v["nama_vendor"], int(v["harga"])),
        )

    conn.commit()
    conn.close()

    return {
        "kode_transaksi": kode_tx,
        "booking_id": booking_id,
        "nama_pemesan": nama_pemesan,
        "metode_pembayaran": metode_pembayaran,
        "status_escrow": "ESCROW_TERKUNCI",
        **rincian,
    }
