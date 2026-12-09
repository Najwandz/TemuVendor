document.addEventListener("DOMContentLoaded", () => {
  if (typeof initDummySubscriptionGate === "function") {
    initDummySubscriptionGate("Katalog UMKM & Kontak Vendor");
  }

  const fKota = document.getElementById("filterKota");
  const fKat = document.getElementById("filterKategori");
  const fKlaster = document.getElementById("filterKlaster");
  const tbody = document.getElementById("vendorTableBody");
  const statusEl = document.getElementById("mitraStatus");

  async function loadVendors() {
    const params = new URLSearchParams();
    if (fKota.value) params.set("kota", fKota.value);
    if (fKat.value) params.set("kategori", fKat.value);
    if (fKlaster.value) params.set("klaster", fKlaster.value);

    const qs = params.toString() ? `?${params.toString()}` : "";
    statusEl.textContent = "Mengambil data vendor UMKM dari Backend REST API...";

    try {
      const data = await apiGet(`/vendors${qs}`);
      const vendors = data.vendors || [];
      statusEl.innerHTML = `<span>Menampilkan <strong>${vendors.length}</strong> vendor pernikahan UMKM terverifikasi</span><span>Sumber: SQLite + K-Means Clustering</span>`;

      if (vendors.length === 0) {
        tbody.innerHTML = `<tr><td colspan="10" style="text-align:center; padding:24px; color:#546A7D;">Tidak ada mitra vendor untuk kombinasi filter ini. Ubah filter ke <strong>Semua</strong> untuk melihat seluruh mitra.</td></tr>`;
        return;
      }

      tbody.innerHTML = vendors
        .map(
          (v) => `
          <tr>
            <td><code>${v.kode_vendor}</code></td>
            <td><strong>${v.nama_vendor}</strong><br><small>${v.spesifikasi}</small></td>
            <td>${v.kategori}</td>
            <td>${v.kota}</td>
            <td>${v.gaya_pernikahan}</td>
            <td>${v.kapasitas_maks} org</td>
            <td><strong>${formatRupiah(v.harga)}</strong></td>
            <td><span class="badge">${v.klaster_harga}</span></td>
            <td>${renderVendorContacts(v) || '<small style="color:#64748b;">Via Escrow TemuVendor</small>'}</td>
            <td>★ ${v.rating} (${v.jumlah_ulasan})</td>
          </tr>`
        )
        .join("");
    } catch (err) {
      statusEl.innerHTML = `<span style="color:#b91c1c;">Gagal terhubung ke Backend API (${err.message}). Pastikan <code>python app.py</code> di folder <code>backend/</code> sedang berjalan.</span>`;
      tbody.innerHTML = `<tr><td colspan="10" style="text-align:center; padding:24px; color:#b91c1c;">Server backend (<code>http://127.0.0.1:5000</code>) belum aktif.</td></tr>`;
    }
  }

  fKota.addEventListener("change", loadVendors);
  fKat.addEventListener("change", loadVendors);
  fKlaster.addEventListener("change", loadVendors);
  loadVendors();
});