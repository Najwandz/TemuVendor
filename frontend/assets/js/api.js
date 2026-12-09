/**
 * Konfigurasi koneksi Frontend -> Backend REST API TemuVendor
 * Otomatis memakai localhost saat dijalankan di laptop, dan memakai URL Vercel saat online.
 */
const IS_LOCAL =
  window.location.hostname === "127.0.0.1" ||
  window.location.hostname === "localhost";

const API_BASE_URL = IS_LOCAL
  ? "http://127.0.0.1:5000/api"
  : "https://temuvendor-backend.vercel.app/api"; // <-- Ganti dengan domain backend Vercel Anda

function formatRupiah(angka) {
  const num = Number(angka) || 0;
  return "Rp " + Math.round(num).toLocaleString("id-ID");
}

function formatWaDisplay(waRaw) {
  const digits = String(waRaw || "").replace(/\D/g, "");
  if (!digits) return "";
  const local = digits.startsWith("62") ? "0" + digits.slice(2) : digits;
  return local.replace(/(\d{4})(\d{4})(\d+)/, "$1-$2-$3");
}

function renderVendorContacts(v) {
  const waDigits = String(v.whatsapp || "").replace(/\D/g, "");
  const igRaw = String(v.instagram || "").trim();
  const igClean = igRaw.replace(/^@/, "");
  const pesanWa = encodeURIComponent(
    `Halo ${v.nama_vendor}, saya tertarik dengan paket ${v.kategori} dari TemuVendor.`
  );

  const parts = [];
  if (waDigits) {
    parts.push(
      `<a class="contact-chip contact-wa" href="https://wa.me/${waDigits}?text=${pesanWa}" target="_blank" rel="noopener" onclick="event.stopPropagation()">💬 WA: ${formatWaDisplay(waDigits)}</a>`
    );
  }
  if (igClean) {
    parts.push(
      `<a class="contact-chip contact-ig" href="https://instagram.com/${igClean}" target="_blank" rel="noopener" onclick="event.stopPropagation()">📷 @${igClean}</a>`
    );
  }
  return parts.length ? `<div class="contact-row">${parts.join("")}</div>` : "";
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