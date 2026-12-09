document.addEventListener("DOMContentLoaded", () => {
  initDummySubscriptionGate("3 Rekomendasi Paket AI & Kontak Vendor");

  const rawHasil = sessionStorage.getItem("temuvendor_hasil");
  const summarySub = document.getElementById("summarySub");
  const alertBox = document.getElementById("alertContainer");
  const pkgGrid = document.getElementById("pkgGrid");

  if (!rawHasil) {
    summarySub.textContent = "Belum ada data simulasi anggaran.";
    alertBox.classList.remove("hidden");
    alertBox.innerHTML = `<h3>Mulai Simulasi Terlebih Dahulu</h3><p>Silakan masukkan kota, jumlah tamu, dan pagu anggaran di halaman utama.</p>`;
    return;
  }

  const hasil = JSON.parse(rawHasil);

  if (!hasil.sukses) {
    summarySub.textContent = "Pagu anggaran perlu disesuaikan agar memenuhi kapasitas tamu.";
    alertBox.classList.remove("hidden");
    alertBox.innerHTML = `<h3>Pagu Anggaran Perlu Disesuaikan</h3><p>${hasil.pesan}</p>`;
    return;
  }

  summarySub.innerHTML = `${hasil.kota} • ${hasil.jumlah_tamu} Tamu • Gaya ${hasil.gaya_pernikahan} • Pagu Maksimal <strong>${formatRupiah(hasil.pagu_anggaran)}</strong> (${hasil.jumlah_kombinasi_dievaluasi} kombinasi valid dievaluasi)`;

  pkgGrid.innerHTML = hasil.paket
    .map(
      (p, idx) => `
      <article class="card pkg-card ${p.unggulan ? "featured" : ""}">
        <div class="pkg-head">
          <h3>${p.judul}</h3>
          <span class="badge ${p.unggulan ? "badge-ai" : ""}">${p.badge}</span>
        </div>
        <div class="pkg-price">${formatRupiah(p.total_harga)}</div>
        <div class="pkg-meta">
          <span>Terpakai ${p.persen_pagu}% pagu</span>
          <span class="save-text">Sisa ${formatRupiah(p.sisa_anggaran)}</span>
        </div>
        <div class="progress-bar"><div class="progress-fill" style="width:${p.persen_pagu}%;"></div></div>
        <div class="ml-score">Skor Kecocokan AI: <strong>${p.skor_cocok}%</strong> • Rating Rata-rata: ★ ${p.rata_rating}</div>

        <ul class="vendor-mini-list">
          ${p.vendors
            .map(
              (v) => `
            <li>
              <div>
                <span class="v-kat">${v.kategori}</span>
                <strong>${v.nama_vendor}</strong>
                <small>${v.spesifikasi} • Klaster: ${v.klaster_harga}</small>
                ${renderVendorContacts(v)}
              </div>
              <span class="v-harga">${formatRupiah(v.harga)}</span>
            </li>`
            )
            .join("")}
        </ul>

        <button class="btn-primary choose-pkg-btn" data-idx="${idx}">
          Lihat Rincian &amp; Pesan via Escrow →
        </button>
      </article>
    `
    )
    .join("");

  document.querySelectorAll(".choose-pkg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = parseInt(btn.getAttribute("data-idx"), 10);
      sessionStorage.setItem(
        "temuvendor_selected_paket",
        JSON.stringify({
          paket: hasil.paket[idx],
          kota: hasil.kota,
          jumlah_tamu: hasil.jumlah_tamu,
          gaya_pernikahan: hasil.gaya_pernikahan,
          pagu_anggaran: hasil.pagu_anggaran,
        })
      );
      window.location.href = "checkout.html";
    });
  });
});