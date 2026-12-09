document.addEventListener("DOMContentLoaded", async () => {
  initDummySubscriptionGate("Rincian Paket & Kontak Vendor");

  const rawSel = sessionStorage.getItem("temuvendor_selected_paket");
  const errorBanner = document.getElementById("errorBanner");
  const successBanner = document.getElementById("successBanner");
  const checkoutContent = document.getElementById("checkoutContent");

  if (!rawSel) {
    checkoutContent.classList.add("hidden");
    errorBanner.classList.remove("hidden");
    errorBanner.innerHTML = `<h3>Paket Belum Dipilih</h3><p>Silakan pilih salah satu dari 3 paket rekomendasi AI atau racik paket manual terlebih dahulu.</p><a href="index.html" class="btn-secondary" style="margin-top:12px;">Kembali ke Simulasi</a>`;
    return;
  }

  const sel = JSON.parse(rawSel);
  const { paket, kota, jumlah_tamu, gaya_pernikahan, pagu_anggaran } = sel;

  document.getElementById("paketTitle").textContent = paket.judul;
  document.getElementById("paketMeta").textContent = `${kota} • ${jumlah_tamu} Tamu • Gaya ${gaya_pernikahan} • Tanpa Biaya Tersembunyi`;

  document.getElementById("vendorBreakdown").innerHTML = paket.vendors
    .map(
      (v) => `
      <li>
        <div>
          <span class="v-kat">${v.kategori} (${v.klaster_harga})</span>
          <strong>${v.nama_vendor}</strong>
          <small>${v.spesifikasi} • ★ ${v.rating} (${v.jumlah_ulasan} ulasan)</small>
          ${renderVendorContacts(v)}
        </div>
        <span class="v-harga">${formatRupiah(v.harga)}</span>
      </li>`
    )
    .join("");

  try {
    const rincian = await apiPost("/escrow/preview", {
      total_harga_paket: paket.total_harga,
      pagu_anggaran: pagu_anggaran,
    });

    const guardEl = document.getElementById("guardPill");
    if (paket.total_harga <= pagu_anggaran) {
      guardEl.className = "guard-pill";
      guardEl.textContent = `✓ Sesuai Pagu ${formatRupiah(pagu_anggaran)} — Sisa Anggaran ${formatRupiah(rincian.sisa_anggaran)}`;
    } else {
      guardEl.className = "over-budget-pill";
      guardEl.textContent = `⚠ Total pilihan manual melebihi pagu sebesar ${formatRupiah(paket.total_harga - pagu_anggaran)}`;
    }

    const dummyPlan = sessionStorage.getItem("temuvendor_dummy_plan") || "Paket Langganan (Simulasi Dummy)";
    document.getElementById("escrowSummary").innerHTML = `
      <div><span>Status Akses Lihat Paket</span><strong class="save-text">${dummyPlan}</strong></div>
      <div><span>Total Harga Paket Transparan</span><strong>${formatRupiah(rincian.total_harga_paket)}</strong></div>
      <div><span>DP Bertahap Escrow (20%)</span><strong>${formatRupiah(rincian.dp_escrow)}</strong></div>
      <div><span>Biaya Keamanan Escrow (1,5%)</span><strong>${formatRupiah(rincian.biaya_escrow)}</strong></div>
      <div class="total-row"><span>Total Pembayaran DP Awal</span><strong>${formatRupiah(rincian.total_bayar_dp)}</strong></div>
    `;
  } catch (err) {
    errorBanner.classList.remove("hidden");
    errorBanner.innerHTML = `<p>Gagal memuat perhitungan Escrow dari backend: ${err.message}</p>`;
  }

  const bookingForm = document.getElementById("bookingForm");
  const bookBtn = document.getElementById("bookBtn");

  bookingForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    errorBanner.classList.add("hidden");
    bookBtn.disabled = true;
    bookBtn.textContent = "Memproses Escrow...";

    try {
      const resp = await apiPost("/bookings", {
        nama_pemesan: document.getElementById("nama_pemesan").value,
        kontak_wa: document.getElementById("kontak_wa").value,
        tanggal_pernikahan: document.getElementById("tanggal_pernikahan").value,
        metode_pembayaran: document.getElementById("metode_pembayaran").value,
        kota,
        jumlah_tamu,
        gaya_pernikahan,
        pagu_anggaran,
        opsi_paket: paket.judul,
        vendors: paket.vendors,
      });

      const tx = resp.transaksi;
      successBanner.classList.remove("hidden");
      successBanner.innerHTML = `
        <h2>✓ Pesanan Terkonfirmasi &amp; Dana DP Terproteksi Escrow</h2>
        <p>Kode Transaksi: <strong>${tx.kode_transaksi}</strong> • Metode: ${tx.metode_pembayaran} • Status: <strong>${tx.status_escrow}</strong></p>
        <p>Total DP Escrow (20% + Biaya Escrow 1,5%): <strong>${formatRupiah(tx.total_bayar_dp)}</strong> | Pelunasan Hari-H: ${formatRupiah(tx.pelunasan_hari_h)}</p>
        <a href="index.html" class="btn-secondary" style="margin-top:12px;">Buat Simulasi Baru</a>
      `;
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      errorBanner.classList.remove("hidden");
      errorBanner.innerHTML = `<h3>Gagal Menyimpan Pesanan</h3><p>${err.message}</p>`;
    } finally {
      bookBtn.disabled = false;
      bookBtn.textContent = "Kunci Paket & Bayar DP via Escrow";
    }
  });
});