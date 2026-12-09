"""
Script Demo Terminal (CLI) untuk menjalankan seluruh alur Data Engineering,
Data Mining (K-Means Clustering), Machine Learning (Recommender + Constraint Optimization),
dan Simulasi Transaksi Escrow TemuVendor tanpa harus membuka browser.
"""

from src.data_engineering.etl_pipeline import run_etl
from src.data_mining.clustering import run_vendor_clustering
from src.machine_learning.recommender_optimizer import racik_paket_pernikahan
from src.services.escrow_service import buat_pesanan_escrow


def main():
    print("=" * 72)
    print("  TEMUVENDOR | Platform Pencocokan Paket Vendor Pernikahan Otomatis")
    print("  Tim ROOT OR ROTI - KOPMA EXPO 2026 (Teknologi & Digitalisasi)")
    print("=" * 72)

    # 1. Data Engineering (ETL)
    df_clean = run_etl()
    print(f"\n[1/4] DATA ENGINEERING (ETL): {len(df_clean)} vendor UMKM bersih dimuat ke SQLite.")

    # 2. Data Mining (K-Means Clustering)
    df_clustered = run_vendor_clustering()
    ringkasan = df_clustered.groupby(["kota", "klaster_harga"]).size().to_dict()
    print(f"[2/4] DATA MINING (K-MEANS): Klaster harga terbentuk -> {ringkasan}")

    # 3. Machine Learning & Constraint Optimization
    kota, tamu, pagu, gaya = "Tasikmalaya", 300, 45_000_000, "Adat Sunda Modern"
    print(f"\n[3/4] MACHINE LEARNING & OPTIMASI:")
    print(f"      Input -> Kota: {kota} | Tamu: {tamu} org | Pagu: Rp {pagu:,} | Gaya: {gaya}".replace(",", "."))

    hasil = racik_paket_pernikahan(kota, tamu, pagu, gaya)
    if not hasil["sukses"]:
        print("      Peringatan:", hasil["pesan"])
        return

    print(f"      Berhasil mengevaluasi {hasil['jumlah_kombinasi_dievaluasi']} kombinasi valid <= Pagu Dana.")
    for p in hasil["paket"]:
        print(f"\n  >> {p['judul']} [{p['badge']}]")
        print(f"     Total: Rp {p['total_harga']:,} ({p['persen_pagu']}% pagu) | Sisa: Rp {p['sisa_anggaran']:,} | Cocok ML: {p['skor_cocok']}%".replace(",", "."))
        for v in p["vendors"]:
            print(f"     - {v['kategori']:12s} | {v['nama_vendor']:26s} | Rp {v['harga']:>10,} | Klaster: {v['klaster_harga']}".replace(",", "."))

    # 4. Simulasi Transaksi Escrow (Opsi 2 - Paket Seimbang)
    paket_pilihan = hasil["paket"][1]
    tx = buat_pesanan_escrow(
        nama_pemesan="Simulasi Calon Pengantin",
        kontak_wa="081234567890",
        kota=kota,
        tanggal_pernikahan="2027-07-18",
        jumlah_tamu=tamu,
        gaya_pernikahan=gaya,
        pagu_anggaran=pagu,
        opsi_paket=paket_pilihan["judul"],
        vendors=paket_pilihan["vendors"],
        metode_pembayaran="QRIS",
    )
    print("\n[4/4] SIMULASI ESCROW AMAN (NON-LANGGANAN):")
    print(f"      Kode Transaksi       : {tx['kode_transaksi']} ({tx['status_escrow']})")
    print(f"      Biaya Simulasi User  : Rp {tx['biaya_simulasi_pengguna']} (100% Gratis)")
    print(f"      DP Aman Escrow (20%) : Rp {tx['dp_escrow']:,}".replace(",", "."))
    print(f"      Biaya Escrow (1,5%)  : Rp {tx['biaya_escrow']:,}".replace(",", "."))
    print(f"      Komisi UMKM (7%)     : Rp {tx['estimasi_komisi_vendor']:,} (Success-based, tanpa iuran bulanan)".replace(",", "."))
    print("=" * 72)


if __name__ == "__main__":
    main()
