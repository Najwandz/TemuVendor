"""
LAYANAN AUTENTIKASI (CUSTOMER & VENDOR) + SISTEM TRIAL 1 HARI
- Role 'customer': otomatis mendapat Trial 1 Hari (24 jam) sejak mendaftar.
  Setelah 24 jam berakhir -> wajib berlangganan (pembayaran masih dummy & terkunci).
- Role 'vendor': dapat masuk ke Portal Vendor untuk menjual/menambahkan paket pernikahan.
"""

import hashlib
import os
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DB_PATH = os.path.join(BASE_DIR, "database", "temuvendor.db")


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def _format_user_status(row: sqlite3.Row) -> Dict[str, Any]:
    now = datetime.now()
    trial_active = False
    remaining_seconds = 0

    if row["role"] == "customer" and row["trial_expires_at"]:
        try:
            exp = datetime.fromisoformat(row["trial_expires_at"])
            diff = int((exp - now).total_seconds())
            if diff > 0:
                trial_active = True
                remaining_seconds = diff
        except ValueError:
            trial_active = False

    is_subscribed = bool(row["is_subscribed"])
    # Customer boleh masuk selama trial 1 hari masih aktif ATAU sudah berlangganan resmi
    can_access = True if row["role"] == "vendor" else (trial_active or is_subscribed)

    return {
        "user_id": row["user_id"],
        "nama": row["nama"],
        "email": row["email"],
        "role": row["role"],
        "trial_started_at": row["trial_started_at"],
        "trial_expires_at": row["trial_expires_at"],
        "trial_active": trial_active,
        "remaining_seconds": remaining_seconds,
        "is_subscribed": is_subscribed,
        "can_access": can_access,
    }


def seed_demo_users(db_path: str = DB_PATH):
    """Menyiapkan 2 akun demo siap pakai (Customer & Vendor) jika belum ada."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    now = datetime.now()
    exp = now + timedelta(days=1)

    demo_accounts = [
        ("Calon Pengantin (Demo)", "customer@temuvendor.id", "123456", "customer", now.isoformat(), exp.isoformat()),
        ("Mitra Vendor UMKM (Demo)", "vendor@temuvendor.id", "123456", "vendor", None, None),
    ]
    for nama, email, pwd, role, t_start, t_exp in demo_accounts:
        cur.execute(
            """
            INSERT OR IGNORE INTO users (nama, email, password_hash, role, trial_started_at, trial_expires_at, is_subscribed)
            VALUES (?, ?, ?, ?, ?, ?, 0)
            """,
            (nama, email, _hash_password(pwd), role, t_start, t_exp),
        )
    conn.commit()
    conn.close()


def register_user(nama: str, email: str, password: str, role: str, db_path: str = DB_PATH) -> Dict[str, Any]:
    role = role.strip().lower()
    if role not in ("customer", "vendor"):
        return {"sukses": False, "pesan": "Peran harus 'customer' atau 'vendor'."}
    if len(password) < 4:
        return {"sukses": False, "pesan": "Password minimal 4 karakter."}

    now = datetime.now()
    t_start = now.isoformat() if role == "customer" else None
    t_exp = (now + timedelta(days=1)).isoformat() if role == "customer" else None

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    try:
        cur.execute(
            """
            INSERT INTO users (nama, email, password_hash, role, trial_started_at, trial_expires_at, is_subscribed)
            VALUES (?, ?, ?, ?, ?, ?, 0)
            """,
            (nama.strip(), email.strip().lower(), _hash_password(password), role, t_start, t_exp),
        )
        conn.commit()
        user_id = cur.lastrowid
        row = cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
        return {"sukses": True, "user": _format_user_status(row)}
    except sqlite3.IntegrityError:
        return {"sukses": False, "pesan": "Email sudah terdaftar. Silakan langsung login."}
    finally:
        conn.close()


def login_user(email: str, password: str, db_path: str = DB_PATH) -> Dict[str, Any]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT * FROM users WHERE LOWER(email) = LOWER(?) AND password_hash = ?",
        (email.strip(), _hash_password(password)),
    ).fetchone()
    conn.close()

    if not row:
        return {"sukses": False, "pesan": "Email atau password salah."}
    return {"sukses": True, "user": _format_user_status(row)}


def get_user_status(user_id: int, db_path: str = DB_PATH) -> Optional[Dict[str, Any]]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM users WHERE user_id = ?", (int(user_id),)).fetchone()
    conn.close()
    return _format_user_status(row) if row else None


def expire_trial_for_demo(user_id: int, db_path: str = DB_PATH) -> Optional[Dict[str, Any]]:
    """Khusus tombol simulasi demo: mengubah masa trial 1 hari menjadi sudah berakhir."""
    past = (datetime.now() - timedelta(minutes=5)).isoformat()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("UPDATE users SET trial_expires_at = ?, is_subscribed = 0 WHERE user_id = ?", (past, int(user_id)))
    conn.commit()
    row = conn.execute("SELECT * FROM users WHERE user_id = ?", (int(user_id),)).fetchone()
    conn.close()
    return _format_user_status(row) if row else None