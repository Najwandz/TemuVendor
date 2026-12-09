-- =========================================================
-- TemuVendor - Skema Basis Data Relasional (SQLite)
-- Tim ROOT OR ROTI | KOPMA EXPO 2026 (Teknologi & Digitalisasi)
-- =========================================================

CREATE TABLE IF NOT EXISTS vendors (
    vendor_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_vendor     TEXT UNIQUE NOT NULL,
    nama_vendor     TEXT NOT NULL,
    kategori        TEXT NOT NULL,          -- Katering, MUA & Busana, Dekorasi, Dokumentasi, Gedung
    kota            TEXT NOT NULL,          -- Tasikmalaya, Bandung, dll.
    gaya_pernikahan TEXT NOT NULL,          -- Adat Sunda Modern, Intimate Garden, Nasional
    harga           INTEGER NOT NULL,       -- Dalam Rupiah (hasil normalisasi ETL)
    kapasitas_maks  INTEGER NOT NULL,       -- Jumlah tamu maksimal yang dilayani
    spesifikasi     TEXT NOT NULL,
    rating          REAL DEFAULT 4.5,
    jumlah_ulasan   INTEGER DEFAULT 0,
    terverifikasi   INTEGER DEFAULT 1,      -- 1 = UMKM terkurasi, 0 = belum
    klaster_harga   TEXT DEFAULT 'Belum Diklaster', -- Hemat, Seimbang, Optimal (hasil K-Means)
    sumber_data     TEXT DEFAULT 'Brosur',  -- PDF, Brosur, Chat WhatsApp
    updated_at      TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bookings (
    booking_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_transaksi      TEXT UNIQUE NOT NULL,
    nama_pemesan        TEXT NOT NULL,
    kontak_wa           TEXT NOT NULL,
    kota                TEXT NOT NULL,
    tanggal_pernikahan  TEXT NOT NULL,
    jumlah_tamu         INTEGER NOT NULL,
    gaya_pernikahan     TEXT NOT NULL,
    pagu_anggaran       INTEGER NOT NULL,
    opsi_paket          TEXT NOT NULL,      -- Paket Hemat / Paket Seimbang / Paket Optimal
    total_harga_paket   INTEGER NOT NULL,
    sisa_anggaran       INTEGER NOT NULL,
    dp_escrow           INTEGER NOT NULL,   -- 20% DP bertahap aman
    biaya_escrow        INTEGER NOT NULL,   -- 1.5% biaya layanan escrow (BMC: 1%-2%)
    estimasi_komisi_umkm INTEGER NOT NULL,  -- 7% success-based dari vendor (BMC: 5%-10%, non-langganan)
    metode_pembayaran   TEXT NOT NULL,      -- QRIS / Virtual Account
    status_escrow       TEXT DEFAULT 'MENUNGGU_DP',
    created_at          TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS booking_items (
    item_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id  INTEGER NOT NULL,
    vendor_id   INTEGER NOT NULL,
    kategori    TEXT NOT NULL,
    nama_vendor TEXT NOT NULL,
    harga       INTEGER NOT NULL,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id),
    FOREIGN KEY (vendor_id) REFERENCES vendors(vendor_id)
);
