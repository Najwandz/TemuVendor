/**
 * Konfigurasi koneksi Frontend -> Backend REST API TemuVendor
 * Ubah API_BASE_URL jika backend dijalankan di host/port berbeda.
 */
const API_BASE_URL = "http://127.0.0.1:5000/api";

function formatRupiah(angka) {
  const num = Number(angka) || 0;
  return "Rp " + Math.round(num).toLocaleString("id-ID");
}

async function apiGet(path) {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    method: "GET",
    headers: { Accept: "application/json" },
  });
  if (!res.ok) {
    throw new Error(`Gagal menghubungi backend (${res.status})`);
  }
  return res.json();
}

async function apiPost(path, body) {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.pesan || `Terjadi kesalahan pada server (${res.status})`);
  }
  return data;
}
