CREATE TABLE IF NOT EXISTS users (
    user_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    nama              TEXT NOT NULL,
    email             TEXT UNIQUE NOT NULL,
    password_hash     TEXT NOT NULL,
    role              TEXT NOT NULL,         -- 'customer' atau 'vendor'
    trial_started_at  TEXT,                  -- ISO timestamp mulai trial 1 hari
    trial_expires_at  TEXT,                  -- ISO timestamp berakhir trial (+24 jam)
    is_subscribed     INTEGER DEFAULT 0,     -- 0 = belum berlangganan, 1 = aktif
    created_at        TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS vendors (
    vendor_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_vendor     TEXT UNIQUE NOT NULL,
    nama_vendor     TEXT NOT NULL,
    kategori        TEXT NOT NULL,
    kota            TEXT NOT NULL,
    gaya_pernikahan TEXT NOT NULL,
    harga           INTEGER NOT NULL,
    kapasitas_maks  INTEGER NOT NULL,
    spesifikasi     TEXT NOT NULL,
    rating          REAL DEFAULT 4.5,
    jumlah_ulasan   INTEGER DEFAULT 0,
    terverifikasi   INTEGER DEFAULT 1,
    klaster_harga   TEXT DEFAULT 'Belum Diklaster',
    sumber_data     TEXT DEFAULT 'Brosur',
    whatsapp        TEXT DEFAULT '',
    instagram       TEXT DEFAULT '',
    owner_user_id   INTEGER DEFAULT NULL,
    updated_at      TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bookings (
    booking_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_transaksi       TEXT UNIQUE NOT NULL,
    nama_pemesan         TEXT NOT NULL,
    kontak_wa            TEXT NOT NULL,
    kota                 TEXT NOT NULL,
    tanggal_pernikahan   TEXT NOT NULL,
    jumlah_tamu          INTEGER NOT NULL,
    gaya_pernikahan      TEXT NOT NULL,
    pagu_anggaran        INTEGER NOT NULL,
    opsi_paket           TEXT NOT NULL,
    total_harga_paket    INTEGER NOT NULL,
    sisa_anggaran        INTEGER NOT NULL,
    dp_escrow            INTEGER NOT NULL,
    biaya_escrow         INTEGER NOT NULL,
    estimasi_komisi_umkm INTEGER NOT NULL,
    metode_pembayaran    TEXT NOT NULL,
    status_escrow        TEXT DEFAULT 'MENUNGGU_DP',
    created_at           TEXT DEFAULT CURRENT_TIMESTAMP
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