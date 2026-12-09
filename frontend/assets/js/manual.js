document.addEventListener("DOMContentLoaded", () => {
  initDummySubscriptionGate("Opsi Pilih Vendor Manual & Kontak UMKM");

  const mKota = document.getElementById("mKota");
  const mTamu = document.getElementById("mTamu");
  const mPagu = document.getElementById("mPagu");
  const mGaya = document.getElementById("mGaya");
  const container = document.getElementById("manualCategories");
  const selectedList = document.getElementById("manualSelectedList");
  const budgetPill = document.getElementById("manualBudgetPill");
  const sumPagu = document.getElementById("sumPagu");
  const sumTotal = document.getElementById("sumTotal");
  const proceedBtn = document.getElementById("proceedManualBtn");

  const KATEGORI_ORDER = ["Katering", "Dekorasi", "MUA & Busana", "Dokumentasi", "Gedung"];
  let allVendors = [];
  let selectedByCategory = {};

  const savedPayload = sessionStorage.getItem("temuvendor_payload");
  if (savedPayload) {
    try {
      const p = JSON.parse(savedPayload);
      if (p.kota) mKota.value = p.kota;
      if (p.jumlah_tamu) mTamu.value = p.jumlah_tamu;
      if (p.pagu_anggaran) mPagu.value = p.pagu_anggaran;
    } catch (_) {}
  }

  function updateSummary() {
    const pagu = parseInt(mPagu.value || "0", 10);
    sumPagu.textContent = formatRupiah(pagu);

    const chosen = KATEGORI_ORDER.map((k) => selectedByCategory[k]).filter(Boolean);
    const total = chosen.reduce((acc, v) => acc + Number(v.harga || 0), 0);
    sumTotal.textContent = formatRupiah(total);

    if (chosen.length === 0) {
      budgetPill.className = "guard-pill";
      budgetPill.textContent = "Pilih vendor pada setiap kategori sesuai selera Anda";
      selectedList.innerHTML = `<li><small>Klik kartu vendor di sebelah kiri untuk mulai meracik paket sendiri.</small></li>`;
      proceedBtn.disabled = true;
      return;
    }

    const selisih = pagu - total;
    if (selisih >= 0) {
      budgetPill.className = "guard-pill";
      budgetPill.textContent = `✓ Sesuai Pagu — Sisa Anggaran ${formatRupiah(selisih)}`;
    } else {
      budgetPill.className = "over-budget-pill";
      budgetPill.textContent = `⚠ Melebihi Pagu sebesar ${formatRupiah(Math.abs(selisih))}`;
    }

    selectedList.innerHTML = chosen
      .map(
        (v) => `
        <li>
          <div>
            <span class="v-kat">${v.kategori}</span>
            <strong>${v.nama_vendor}</strong>
            ${renderVendorContacts(v)}
          </div>
          <span class="v-harga">${formatRupiah(v.harga)}</span>
        </li>`
      )
      .join("");

    proceedBtn.disabled = false;
  }

  function renderCategories() {
    const tamu = parseInt(mTamu.value || "0", 10);
    const gaya = mGaya.value;

    const filtered = allVendors.filter((v) => {
      const okTamu = Number(v.kapasitas_maks) >= tamu;
      const okGaya = !gaya || v.gaya_pernikahan === gaya;
      return okTamu && okGaya;
    });

    Object.keys(selectedByCategory).forEach((kat) => {
      const cur = selectedByCategory[kat];
      if (cur && !filtered.some((v) => v.vendor_id === cur.vendor_id)) {
        delete selectedByCategory[kat];
      }
    });

    container.innerHTML = KATEGORI_ORDER.map((kat) => {
      const list = filtered.filter((v) => v.kategori === kat);
      const picked = selectedByCategory[kat];
      return `
        <section class="card cat-section">
          <h3>
            <span>${kat} (${list.length} pilihan)</span>
            <span class="badge">${picked ? "✓ Terpilih: " + picked.nama_vendor : "Belum dipilih"}</span>
          </h3>
          ${
            list.length === 0
              ? `<p style="font-size:0.86rem; color:#5B7184;">Tidak ada vendor ${kat} untuk filter kapasitas/gaya ini.</p>`
              : `<div class="manual-vendor-grid">
                  ${list
                    .map((v) => {
                      const isSel = picked && picked.vendor_id === v.vendor_id;
                      return `
                        <div class="vendor-pick-card ${isSel ? "selected" : ""}" data-kat="${kat}" data-id="${v.vendor_id}">
                          <div class="vpc-top">
                            <div class="vpc-name">${isSel ? "✓ " : ""}${v.nama_vendor}</div>
                            <div class="vpc-price">${formatRupiah(v.harga)}</div>
                          </div>
                          <div class="vpc-meta">${v.spesifikasi}</div>
                          <div class="vpc-meta">Gaya: <strong>${v.gaya_pernikahan}</strong> • Maks ${v.kapasitas_maks} org • Klaster: <strong>${v.klaster_harga}</strong> • ★ ${v.rating}</div>
                          ${renderVendorContacts(v)}
                        </div>
                      `;
                    })
                    .join("")}
                </div>`
          }
        </section>
      `;
    }).join("");

    container.querySelectorAll(".vendor-pick-card").forEach((card) => {
      card.addEventListener("click", () => {
        const kat = card.getAttribute("data-kat");
        const id = parseInt(card.getAttribute("data-id"), 10);
        const found = filtered.find((v) => v.vendor_id === id);
        if (!found) return;

        if (selectedByCategory[kat] && selectedByCategory[kat].vendor_id === id) {
          delete selectedByCategory[kat];
        } else {
          selectedByCategory[kat] = found;
        }
        renderCategories();
        updateSummary();
      });
    });

    updateSummary();
  }

  async function loadCityVendors() {
    container.innerHTML = `<div class="card loading-box">Mengambil vendor UMKM di ${mKota.value} dari Backend API...</div>`;
    try {
      const data = await apiGet(`/vendors?kota=${encodeURIComponent(mKota.value)}`);
      allVendors = data.vendors || [];
      selectedByCategory = {};
      renderCategories();
    } catch (err) {
      container.innerHTML = `<div class="alert-box"><h3>Gagal Memuat Vendor</h3><p>${err.message}. Pastikan server backend berjalan di port 5000.</p></div>`;
    }
  }

  mKota.addEventListener("change", loadCityVendors);
  mTamu.addEventListener("input", renderCategories);
  mPagu.addEventListener("input", updateSummary);
  mGaya.addEventListener("change", renderCategories);

  proceedBtn.addEventListener("click", () => {
    const chosen = KATEGORI_ORDER.map((k) => selectedByCategory[k]).filter(Boolean);
    if (chosen.length === 0) return;

    const total = chosen.reduce((acc, v) => acc + Number(v.harga || 0), 0);
    const pagu = parseInt(mPagu.value || "0", 10);
    sessionStorage.setItem(
      "temuvendor_selected_paket",
      JSON.stringify({
        paket: {
          slug: "manual",
          judul: "Paket Pilihan Manual (Custom Sesuai Selera)",
          badge: "Pilihan Sendiri",
          unggulan: false,
          total_harga: total,
          sisa_anggaran: Math.max(0, pagu - total),
          vendors: chosen,
        },
        kota: mKota.value,
        jumlah_tamu: parseInt(mTamu.value || "300", 10),
        gaya_pernikahan: mGaya.value || "Custom Sesuai Selera",
        pagu_anggaran: pagu,
      })
    );
    window.location.href = "checkout.html";
  });

  loadCityVendors();
});