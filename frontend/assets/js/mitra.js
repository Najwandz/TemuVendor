document.addEventListener("DOMContentLoaded", () => {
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
      statusEl.innerHTML = `<span>Menampilkan <strong>${data.total}</strong> vendor pernikahan UMKM terverifikasi</span><span>Sumber: SQLite + K-Means Clustering</span>`;
      tbody.innerHTML = data.vendors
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
            <td>★ ${v.rating} (${v.jumlah_ulasan})</td>
          </tr>`
        )
        .join("");
    } catch (err) {
      statusEl.innerHTML = `<span style="color:#b91c1c;">Gagal terhubung ke Backend API (${err.message}). Jalankan <code>python app.py</code> di folder <code>backend/</code> terlebih dahulu.</span>`;
      tbody.innerHTML = "";
    }
  }

  fKota.addEventListener("change", loadVendors);
  fKat.addEventListener("change", loadVendors);
  fKlaster.addEventListener("change", loadVendors);
  loadVendors();
});
