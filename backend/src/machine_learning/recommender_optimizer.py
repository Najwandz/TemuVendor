"""
PILAR 3 - MACHINE LEARNING (RECOMMENDATION SYSTEM) & CONSTRAINT OPTIMIZATION
Memadukan Cosine Similarity untuk kecocokan gaya pernikahan + kualitas vendor
dengan Constraint Optimization agar total biaya 3 paket DIJAMIN <= pagu anggaran
dan kapasitas tiap vendor memenuhi jumlah tamu.
"""

import itertools
import os
import sqlite3
from typing import Dict, List, Any
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DB_PATH = os.path.join(BASE_DIR, "database", "temuvendor.db")

GAYA_LIST = ["Adat Sunda Modern", "Intimate Garden", "Nasional"]
KATEGORI_DEFAULT = ["Katering", "Dekorasi", "MUA & Busana", "Dokumentasi", "Gedung"]


def _encode_style_vector(gaya: str, rating_norm: float, verified: float) -> np.ndarray:
    """Mengubah profil gaya & kualitas vendor menjadi vektor numerik untuk Cosine Similarity."""
    one_hot = [1.0 if gaya.lower() == g.lower() else 0.15 for g in GAYA_LIST]
    return np.array(one_hot + [rating_norm, verified], dtype=float).reshape(1, -1)


def _hitung_skor_kecocokan(df_vendor: pd.DataFrame, gaya_target: str) -> pd.Series:
    """Menghitung skor rekomendasi (0-100%) tiap vendor menggunakan Cosine Similarity."""
    user_vec = _encode_style_vector(gaya_target, rating_norm=1.0, verified=1.0)
    scores = []
    for _, row in df_vendor.iterrows():
        rating_norm = min(1.0, max(0.0, (float(row["rating"]) - 3.5) / 1.5))
        v_vec = _encode_style_vector(row["gaya_pernikahan"], rating_norm, float(row["terverifikasi"]))
        sim = float(cosine_similarity(user_vec, v_vec)[0][0])
        scores.append(round(sim * 100.0, 2))
    return pd.Series(scores, index=df_vendor.index)


def racik_paket_pernikahan(
    kota: str,
    jumlah_tamu: int,
    pagu_anggaran: int,
    gaya_pernikahan: str,
    kategori_dipilih: List[str] = None,
    db_path: str = DB_PATH,
) -> Dict[str, Any]:
    """
    Menghasilkan 3 opsi kombinasi paket pernikahan lintas vendor:
      1. Opsi 1 - Paket Hemat     (Prioritas penghematan dana terbesar)
      2. Opsi 2 - Paket Seimbang  (Rekomendasi AI: keseimbangan skor ML + pagu)
      3. Opsi 3 - Paket Optimal   (Fasilitas & kualitas maksimal <= pagu dana)
    """
    if not kategori_dipilih:
        kategori_dipilih = KATEGORI_DEFAULT

    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query(
        """
        SELECT * FROM vendors
        WHERE LOWER(kota) = LOWER(?)
          AND terverifikasi = 1
          AND kapasitas_maks >= ?
        """,
        conn,
        params=(kota.strip(), int(jumlah_tamu)),
    )
    conn.close()

    if df.empty:
        return {
            "sukses": False,
            "pesan": f"Belum ada vendor terverifikasi di {kota} untuk kapasitas {jumlah_tamu} tamu.",
            "paket": [],
        }

    # Hitung skor kecocokan ML (Cosine Similarity) untuk setiap vendor kandidat
    df["skor_ml"] = _hitung_skor_kecocokan(df, gaya_pernikahan)

    # Susun kandidat per kategori & cek kelayakan minimum
    kandidat_per_kat = []
    min_total_feasible = 0
    for kat in kategori_dipilih:
        sub = df[df["kategori"] == kat].copy()
        if sub.empty:
            return {
                "sukses": False,
                "pesan": f"Kategori '{kat}' di {kota} belum memiliki vendor berkapasitas >= {jumlah_tamu} tamu.",
                "paket": [],
            }
        min_total_feasible += int(sub["harga"].min())
        sub = sub.sort_values(by=["harga", "skor_ml"], ascending=[True, False]).head(6)
        kandidat_per_kat.append(sub.to_dict("records"))

    if min_total_feasible > pagu_anggaran:
        return {
            "sukses": False,
            "pesan": (
                f"Pagu anggaran Rp {pagu_anggaran:,.0f} masih di bawah biaya minimum realistis "
                f"untuk {jumlah_tamu} tamu di {kota} (minimal Rp {min_total_feasible:,.0f}). "
                f"Silakan naikkan pagu atau sesuaikan jumlah tamu."
            ).replace(",", "."),
            "minimal_pagu": min_total_feasible,
            "paket": [],
        }

    # CONSTRAINT OPTIMIZATION: Evaluasi kombinasi lintas vendor dengan batas keras total <= pagu_anggaran
    valid_combos = []
    for combo in itertools.product(*kandidat_per_kat):
        total_harga = sum(v["harga"] for v in combo)
        if total_harga > pagu_anggaran:
            continue  # Hard Constraint: ANTI-BENGKAK BIAYA

        avg_ml = float(np.mean([v["skor_ml"] for v in combo]))
        avg_rating = float(np.mean([v["rating"] for v in combo]))
        rasio_pagu = total_harga / pagu_anggaran
        sisa_dana = pagu_anggaran - total_harga

        n_gaya_cocok = sum(1 for v in combo if v["gaya_pernikahan"].lower() == gaya_pernikahan.lower())
        rasio_gaya = n_gaya_cocok / len(combo)

        valid_combos.append({
            "vendors": list(combo),
            "vendor_ids": tuple(v["vendor_id"] for v in combo),
            "total_harga": int(total_harga),
            "sisa_anggaran": int(sisa_dana),
            "persen_pagu": round(rasio_pagu * 100, 1),
            "skor_cocok": round(avg_ml, 1),
            "rata_rating": round(avg_rating, 2),
            "rasio_gaya": rasio_gaya,
            "obj_hemat": (1.0 - rasio_pagu) * 55 + (avg_ml / 100.0) * 30 + (avg_rating / 5.0) * 15,
            "obj_seimbang": (avg_ml / 100.0) * 45 + (1.0 - abs(rasio_pagu - 0.94)) * 30 + rasio_gaya * 15 + (avg_rating / 5.0) * 10,
            "obj_optimal": rasio_pagu * 40 + (avg_rating / 5.0) * 35 + (avg_ml / 100.0) * 25,
        })

    if not valid_combos:
        return {
            "sukses": False,
            "pesan": "Tidak ditemukan kombinasi paket yang memenuhi seluruh batasan anggaran.",
            "paket": [],
        }

    dipakai = set()

    # 1. Opsi 2: Paket Seimbang (Rekomendasi AI Utama)
    seimbang = max(valid_combos, key=lambda x: x["obj_seimbang"])
    dipakai.add(seimbang["vendor_ids"])

    # 2. Opsi 1: Paket Hemat
    kandidat_hemat = [
        c for c in valid_combos
        if c["vendor_ids"] not in dipakai and c["total_harga"] < seimbang["total_harga"]
    ]
    if not kandidat_hemat:
        kandidat_hemat = [c for c in valid_combos if c["vendor_ids"] not in dipakai] or [seimbang]
    hemat = max(kandidat_hemat, key=lambda x: x["obj_hemat"])
    dipakai.add(hemat["vendor_ids"])

    # 3. Opsi 3: Paket Optimal
    kandidat_optimal = [
        c for c in valid_combos
        if c["vendor_ids"] not in dipakai and c["total_harga"] >= seimbang["total_harga"]
    ]
    if not kandidat_optimal:
        kandidat_optimal = [c for c in valid_combos if c["vendor_ids"] not in dipakai] or [seimbang]
    optimal = max(kandidat_optimal, key=lambda x: x["obj_optimal"])

    def format_paket(slug, judul, badge, unggulan, data):
        return {
            "slug": slug,
            "judul": judul,
            "badge": badge,
            "unggulan": unggulan,
            "total_harga": data["total_harga"],
            "sisa_anggaran": data["sisa_anggaran"],
            "persen_pagu": data["persen_pagu"],
            "skor_cocok": data["skor_cocok"],
            "rata_rating": data["rata_rating"],
            "vendors": data["vendors"],
        }

    hasil_3_paket = [
        format_paket("hemat", "Opsi 1 • Paket Hemat", f"Hemat Rp {hemat['sisa_anggaran']:,}".replace(",", "."), False, hemat),
        format_paket("seimbang", "Opsi 2 • Paket Seimbang", "★ REKOMENDASI AI", True, seimbang),
        format_paket("optimal", "Opsi 3 • Paket Optimal", "Fasilitas Maksimal", False, optimal),
    ]

    return {
        "sukses": True,
        "kota": kota,
        "jumlah_tamu": int(jumlah_tamu),
        "pagu_anggaran": int(pagu_anggaran),
        "gaya_pernikahan": gaya_pernikahan,
        "jumlah_kombinasi_dievaluasi": len(valid_combos),
        "paket": hasil_3_paket,
    }


if __name__ == "__main__":
    res = racik_paket_pernikahan(
        kota="Tasikmalaya",
        jumlah_tamu=300,
        pagu_anggaran=45_000_000,
        gaya_pernikahan="Adat Sunda Modern",
    )
    print(f"Status: {res['sukses']} | Kombinasi valid <= Pagu: {res.get('jumlah_kombinasi_dievaluasi')}")
    for p in res["paket"]:
        print(f"\n=== {p['judul']} ({p['badge']}) ===")
        print(f"Total: Rp {p['total_harga']:,} | Sisa: Rp {p['sisa_anggaran']:,} ({p['persen_pagu']}% pagu) | Cocok: {p['skor_cocok']}%")
        for v in p["vendors"]:
            print(f"  - [{v['kategori']:12s}] {v['nama_vendor']:28s} | Rp {v['harga']:>10,} | Klaster: {v['klaster_harga']}")
