"""
PILAR 1 - DATA ENGINEERING (ETL PIPELINE)
Menormalisasi daftar harga paket vendor pernikahan dari format tidak terstruktur
(PDF, brosur, chat WhatsApp) ke dalam CSV bersih & basis data relasional SQLite.
"""

import json
import os
import re
import sqlite3
import pandas as pd

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW_PATH = os.path.join(BASE_DIR, "data", "raw", "raw_vendor_brochures.json")
SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")

IS_VERCEL = bool(os.environ.get("VERCEL"))
PROCESSED_CSV = (
    "/tmp/vendors_clean.csv"
    if IS_VERCEL
    else os.path.join(BASE_DIR, "data", "processed", "vendors_clean.csv")
)
DB_PATH = (
    "/tmp/temuvendor.db"
    if IS_VERCEL
    else os.path.join(BASE_DIR, "database", "temuvendor.db")
)

KATEGORI_MAP = {
    "katering": "Katering",
    "catering": "Katering",
    "dekor": "Dekorasi",
    "pelaminan": "Dekorasi",
    "mua": "MUA & Busana",
    "rias": "MUA & Busana",
    "bridal": "MUA & Busana",
    "busana": "MUA & Busana",
    "foto": "Dokumentasi",
    "video": "Dokumentasi",
    "dokumentasi": "Dokumentasi",
    "gedung": "Gedung",
    "venue": "Gedung",
    "aula": "Gedung",
}


def normalisasi_harga(harga_raw) -> int:
    """Mengubah format mentah seperti 'Rp 19.000.000,-', '17,5 jt', '4,5jt' menjadi integer Rupiah."""
    if isinstance(harga_raw, (int, float)):
        return int(harga_raw)
    teks = str(harga_raw).strip().lower()
    match_jt = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:jt|juta)", teks)
    if match_jt:
        angka = float(match_jt.group(1).replace(",", "."))
        return int(round(angka * 1_000_000))
    digits = re.sub(r"[^\d]", "", teks)
    return int(digits) if digits else 0


def normalisasi_kapasitas(kap_raw) -> int:
    """Mengekstrak kapasitas tamu maksimum dari teks seperti 'max 400 org' atau '350 tamu'."""
    if isinstance(kap_raw, (int, float)):
        return int(kap_raw)
    match = re.search(r"(\d+)", str(kap_raw))
    return int(match.group(1)) if match else 300


def normalisasi_kategori(kat_raw: str) -> str:
    """Menyeragamkan variasi nama kategori vendor menjadi 5 kategori standar."""
    low = str(kat_raw).strip().lower()
    for kata_kunci, standar in KATEGORI_MAP.items():
        if kata_kunci in low:
            return standar
    return kat_raw.strip().title()


def run_etl(raw_path: str = RAW_PATH, db_path: str = DB_PATH) -> pd.DataFrame:
    """Menjalankan proses Extract -> Transform -> Load (ETL) secara end-to-end."""
    # 1. EXTRACT
    with open(raw_path, "r", encoding="utf-8") as f:
        raw_records = json.load(f)

    # 2. TRANSFORM
    cleaned = []
    seen_codes = set()
    for row in raw_records:
        kode = str(row["kode"]).strip().upper()
        if kode in seen_codes:
            continue
        seen_codes.add(kode)

        harga = normalisasi_harga(row["harga_mentah"])
        kapasitas = normalisasi_kapasitas(row["kapasitas_raw"])
        if harga <= 0:
            continue

        nama = str(row["nama"]).strip()
        wa_val = re.sub(r"[^\d]", "", str(row.get("whatsapp", "")))
        ig_val = str(row.get("instagram", "")).strip()
        if ig_val and not ig_val.startswith("@"):
            ig_val = "@" + ig_val

        cleaned.append({
            "kode_vendor": kode,
            "nama_vendor": nama,
            "kategori": normalisasi_kategori(row["kategori"]),
            "kota": str(row["kota"]).strip().title(),
            "gaya_pernikahan": str(row["gaya"]).strip(),
            "harga": harga,
            "kapasitas_maks": kapasitas,
            "spesifikasi": str(row["spesifikasi"]).strip(),
            "rating": round(float(row.get("rating", 4.5)), 2),
            "jumlah_ulasan": int(row.get("ulasan", 0)),
            "terverifikasi": 1,
            "klaster_harga": "Belum Diklaster",
            "sumber_data": str(row.get("sumber", "Brosur")).strip(),
            "whatsapp": wa_val,
            "instagram": ig_val,
        })

    df = pd.DataFrame(cleaned)
    os.makedirs(os.path.dirname(PROCESSED_CSV), exist_ok=True)
    df.to_csv(PROCESSED_CSV, index=False, encoding="utf-8")

    # 3. LOAD ke Basis Data Relasional SQLite
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    with open(SCHEMA_PATH, "r", encoding="utf-8") as sf:
        conn.executescript(sf.read())

    cur = conn.cursor()
    for _, r in df.iterrows():
        cur.execute("""
            INSERT INTO vendors (
                kode_vendor, nama_vendor, kategori, kota, gaya_pernikahan,
                harga, kapasitas_maks, spesifikasi, rating, jumlah_ulasan,
                terverifikasi, klaster_harga, sumber_data, whatsapp, instagram
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(kode_vendor) DO UPDATE SET
                nama_vendor=excluded.nama_vendor,
                kategori=excluded.kategori,
                kota=excluded.kota,
                gaya_pernikahan=excluded.gaya_pernikahan,
                harga=excluded.harga,
                kapasitas_maks=excluded.kapasitas_maks,
                spesifikasi=excluded.spesifikasi,
                rating=excluded.rating,
                jumlah_ulasan=excluded.jumlah_ulasan,
                sumber_data=excluded.sumber_data,
                whatsapp=excluded.whatsapp,
                instagram=excluded.instagram
        """, (
            r["kode_vendor"], r["nama_vendor"], r["kategori"], r["kota"],
            r["gaya_pernikahan"], int(r["harga"]), int(r["kapasitas_maks"]),
            r["spesifikasi"], float(r["rating"]), int(r["jumlah_ulasan"]),
            int(r["terverifikasi"]), r["klaster_harga"], r["sumber_data"],
            r["whatsapp"], r["instagram"],
        ))

    conn.commit()
    conn.close()
    return df


if __name__ == "__main__":
    df_clean = run_etl()
    print(f"[ETL SELESAI] {len(df_clean)} vendor unik berhasil dinormalisasi & disimpan ke SQLite.")